from asyncio import gather
from json import loads
from os import environ

import nats
import pytest
from dishka import Provider, Scope, provide
from papilio.infra.db.connection import DBConnection
from papilio.infra.db.uow import PGUnitOfWork
from sqlalchemy import event

from src.apps.core.downloader.handler.app.interfaces.jobs import (
    IDownloadHandler,
    IDownloadJobExecution,
    IDownloadJobStatus,
)
from src.apps.core.downloader.handler.domain.dtos.requests import (
    DownloadJobBatch,
    DownloadTextRequest,
)
from src.apps.core.downloader.handler.domain.status import DownloadStatus
from src.apps.core.downloader.handler.infra.broker.config import BrokerConfig
from src.apps.core.downloader.links.app.interfaces.redirects import (
    ILinkRedirect,
)
from src.apps.core.downloader.links.domain.errors import LinkError
from src.apps.core.users.profiles.app.interfaces.commands import IUserStart
from src.apps.core.users.profiles.domain.dtos.start import BotUserStart
from src.bootstrap.api import create_api_app
from src.settings.config import DownloaderSettings, NatsConfig

pytestmark = pytest.mark.integration


@pytest.mark.parametrize("connected", [True, False])
async def test_admits_independent_links_and_exposes_only_owned_statuses(
    pg: DownloaderSettings, connected: bool
) -> None:
    server = environ.get("PAPILIO_TEST_NATS_URL")
    if connected and not server:
        pytest.skip(
            "Set PAPILIO_TEST_NATS_URL to an isolated JetStream server"
        )
    if connected:
        assert server is not None
        pg.nats = NatsConfig(servers=[server])

    original = "https://www.instagram.com/p/abc123/"
    invalid = "https://www.youtube.com/watch?v=invalid"
    short = "https://t.co/second"
    other = "https://www.instagram.com/reel/abc234/"
    broken = "https://t.co/missing"
    text = (
        f"first {original}\n bad {invalid}\n next {short}\n"
        f"again {original}\n {broken}"
    )

    class Redirects:
        async def location(self, url: str) -> str:
            if url == broken:
                raise LinkError("short_link_unavailable")
            assert url == short
            return other

    class Fixtures(Provider):
        redirects = provide(
            Redirects, provides=ILinkRedirect, scope=Scope.APP, override=True
        )

    app = create_api_app(pg, providers=(Fixtures(),))
    async with app.router.lifespan_context(app):
        container = app.state.dishka_container
        async with container() as scope:
            profiles = await scope.get(IUserStart)
            owner = await profiles.register(
                BotUserStart(telegram_user_id=67532110, first_name="Owner")
            )
            stranger = await profiles.register(
                BotUserStart(telegram_user_id=67532111, first_name="Stranger")
            )
        handler = await container.get(IDownloadHandler)
        statuses = await container.get(IDownloadJobStatus)
        jobs = await container.get(IDownloadJobExecution)
        database = await container.get(DBConnection[PGUnitOfWork])
        statements: list[str] = []

        def record(
            _connection: object,
            _cursor: object,
            statement: str,
            _parameters: object,
            _context: object,
            _executemany: bool,
        ) -> None:
            statements.append(statement)

        event.listen(
            database.engine.sync_engine, "before_cursor_execute", record
        )
        try:
            result = await handler.submit_text(
                DownloadTextRequest(profile_id=owner.id, text=text)
            )
            assert len(statements) == 2
            assert statements[0].startswith("SELECT")
            assert statements[1].startswith("INSERT INTO tbl_download_jobs")
            statements.clear()
            assert (
                await handler.submit_text(
                    DownloadTextRequest(profile_id=owner.id, text="no links")
                )
                == ()
            )
            with pytest.raises(LinkError, match="too_many_links"):
                await handler.submit_text(
                    DownloadTextRequest(
                        profile_id=owner.id, text=(original + "\n") * 101
                    )
                )
            assert not statements
        finally:
            event.remove(
                database.engine.sync_engine, "before_cursor_execute", record
            )
        assert [item.offset for item in result] == [
            text.index(original),
            text.index(invalid),
            text.index(short),
            text.rindex(original),
            text.index(broken),
        ]
        assert result[1].download_id is result[4].download_id is None
        assert result[1].error == "invalid_source_identity"
        assert result[4].error == "short_link_unavailable"

        ids = [
            item.download_id for item in result if item.download_id is not None
        ]
        assert len(set(ids)) == len(ids) == 3
        expected_error = (
            None if connected else "download_publication_unconfirmed"
        )
        assert [result[i].error for i in (0, 2, 3)] == [expected_error] * 3
        lookup = DownloadJobBatch(ids=[ids[2], ids[0], ids[2], ids[1]])
        event.listen(
            database.engine.sync_engine, "before_cursor_execute", record
        )
        try:
            owned = await statuses.find_owned_batch(owner.id, lookup)
            assert len(statements) == 1
            assert "source_url" not in statements[0]
        finally:
            event.remove(
                database.engine.sync_engine, "before_cursor_execute", record
            )
        assert [item.id for item in owned] == [ids[2], ids[0], ids[1]]
        assert all(item.status is DownloadStatus.READY for item in owned)
        assert await statuses.find_owned_batch(stranger.id, lookup) == ()
        assert not await handler.cancel_ready(stranger.id, ids[0])
        if connected:
            assert server is not None
            async with await nats.connect(server) as connection:
                jetstream = connection.jetstream()
                state = (
                    await jetstream.stream_info(BrokerConfig.stream.name)
                ).state
                assert state.last_seq is not None
                events = [
                    await jetstream.get_msg(BrokerConfig.stream.name, seq=seq)
                    for seq in range(state.last_seq - 2, state.last_seq + 1)
                ]
                assert {
                    loads(message.data or b"{}")["download_id"]
                    for message in events
                } == set(ids)
                assert all(
                    set(loads(message.data or b"{}")) == {"download_id"}
                    for message in events
                )
                for message in events:
                    assert message.seq is not None
                    await jetstream.delete_msg(
                        BrokerConfig.stream.name, message.seq
                    )

        assert await handler.cancel_ready(owner.id, ids[0])
        assert await jobs.claim(ids[0]) is None
        assert not await handler.cancel_ready(owner.id, ids[0])
        assert not await handler.enqueue_ready(owner.id, ids[0])
        cancelled = await statuses.find_owned(owner.id, ids[0])
        assert (
            cancelled is not None
            and cancelled.status is DownloadStatus.CANCELLED
        )

        claimed = await jobs.claim(ids[1])
        assert claimed is not None and claimed.source_url == other
        assert not await handler.cancel_ready(owner.id, ids[1])
        cancelled_by_owner, claim = await gather(
            handler.cancel_ready(owner.id, ids[2]), jobs.claim(ids[2])
        )
        assert cancelled_by_owner != (claim is not None)
        if claim is not None:
            assert claim.source_url == original
