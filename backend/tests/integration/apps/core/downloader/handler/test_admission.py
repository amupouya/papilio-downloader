from asyncio import gather
from json import loads

import pytest
from dishka import Provider, Scope, provide
from papilio.infra.db.connection import DBConnection
from papilio.infra.db.uow import PGUnitOfWork
from sqlalchemy import delete, event, select
from sqlmodel import col

from src.apps.core.downloader.handler.app.interfaces.jobs import (
    IDownloadJobAdmission,
    IDownloadJobExecution,
    IDownloadJobStatus,
)
from src.apps.core.downloader.handler.domain.dtos.requests import (
    DownloadJobBatch,
    DownloadRequest,
    DownloadTextRequest,
)
from src.apps.core.downloader.handler.domain.status import DownloadStatus
from src.apps.core.downloader.handler.infra.broker.config import BrokerConfig
from src.apps.core.downloader.handler.infra.pg.tables import DownloadJobTable
from src.apps.core.downloader.links.app.interfaces.redirects import (
    ILinkRedirect,
)
from src.apps.core.downloader.links.domain.errors import LinkError
from src.apps.core.media.formats.app.interfaces.preferences import (
    IFormatPreferences,
)
from src.apps.core.media.formats.domain.options import OutputFormat
from src.apps.core.users.profiles.app.interfaces.commands import IUserStart
from src.apps.core.users.profiles.domain.dtos.start import BotUserStart
from src.bootstrap.api import create_api_app
from src.bootstrap.outbox import pending
from src.settings.config import DownloaderSettings

pytestmark = pytest.mark.integration


async def test_admits_independent_links_and_exposes_only_owned_statuses(
    pg: DownloaderSettings,
) -> None:
    original = "https://www.instagram.com/p/abc123/"
    invalid = "https://www.youtube.com/watch?v=invalid"
    short = "https://t.co/second"
    broken = "https://t.co/missing"
    text = (
        f"first {original}\n bad {invalid}\n next {short}\n"
        f"again {original}\n {broken}"
    )

    class Redirects:
        async def location(self, url: str) -> str:
            pytest.fail(f"Admission opened a redirect: {url}")

    class Fixtures(Provider):
        redirects = provide(
            Redirects, provides=ILinkRedirect, scope=Scope.APP, override=True
        )

    app = create_api_app(pg, providers=(Fixtures(),))
    async with (
        app.router.lifespan_context(app),
        app.state.dishka_container() as request,
    ):
        container = app.state.dishka_container
        async with container() as scope:
            profiles = await scope.get(IUserStart)
            owner = await profiles.register(
                BotUserStart(telegram_user_id=67532110, first_name="Owner")
            )
            stranger = await profiles.register(
                BotUserStart(telegram_user_id=67532111, first_name="Stranger")
            )
            preferences = await scope.get(IFormatPreferences)
            await preferences.save(owner.id, OutputFormat.AUDIO)
        handler = await request.get(IDownloadJobAdmission)
        statuses = await request.get(IDownloadJobStatus)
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
            assert len(statements) == 5
            assert "FROM tbl_format_preferences" in statements[0]
            assert "FROM tbl_user_profiles" in statements[1]
            assert statements[2].startswith("INSERT INTO tbl_download_jobs")
            assert statements[3].startswith("INSERT INTO event_outbox ")
            assert statements[4].startswith("SELECT pg_notify")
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
        assert result[1].download_id is None
        assert result[1].error == "invalid_source_identity"

        ids = [
            item.download_id for item in result if item.download_id is not None
        ]
        assert len(set(ids)) == len(ids) == 4
        assert all(result[i].error is None for i in (0, 2, 3, 4))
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
        event.listen(
            database.engine.sync_engine, "before_cursor_execute", record
        )
        try:
            statements.clear()
            assert not await handler.enqueue_ready(stranger.id, ids[0])
            assert len(statements) == 1
            assert "EXISTS" in statements[0]
            assert "items" not in statements[0]
            assert "source_url" not in statements[0]
        finally:
            event.remove(
                database.engine.sync_engine, "before_cursor_execute", record
            )
        async with database.engine.begin() as connection:
            events = await connection.execute(
                select(pending.c.id, pending.c.payload)
                .where(pending.c.queue == BrokerConfig.ready_subject)
                .order_by(pending.c.id)
            )
            owned_events = {
                key: loads(payload)["event"]
                for key, payload in events.tuples()
                if loads(payload)["event"]["download_id"] in ids
            }
            assert list(owned_events.values()) == [
                {"download_id": id} for id in ids
            ]
            await connection.execute(
                delete(pending).where(pending.c.id.in_(list(owned_events)))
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

        async with container() as scope:
            preferences = await scope.get(IFormatPreferences)
            await preferences.save(owner.id, OutputFormat.VIDEO_360)
        claimed = await jobs.claim(ids[1])
        assert claimed is not None and claimed.source_url == short
        assert claimed.output_format is OutputFormat.AUDIO
        assert not await handler.cancel_ready(owner.id, ids[1])

        async def cancel_from_request() -> bool:
            async with container() as isolated:
                scoped = await isolated.get(IDownloadJobAdmission)
                return await scoped.cancel_ready(owner.id, ids[2])

        cancelled_by_owner, claim = await gather(
            cancel_from_request(), jobs.claim(ids[2])
        )
        assert cancelled_by_owner != (claim is not None)
        if claim is not None:
            assert claim.source_url == original


async def test_rolls_back_the_job_when_outbox_insert_fails(
    pg: DownloaderSettings,
) -> None:
    source = "https://t.co/rollback"
    app = create_api_app(pg)
    async with (
        app.router.lifespan_context(app),
        app.state.dishka_container() as request,
    ):
        container = app.state.dishka_container
        async with container() as scope:
            profiles = await scope.get(IUserStart)
            profile = await profiles.register(
                BotUserStart(telegram_user_id=67532112, first_name="Owner")
            )
        handler = await request.get(IDownloadJobAdmission)
        database = await container.get(DBConnection[PGUnitOfWork])

        def reject_insert(
            _connection: object,
            _cursor: object,
            statement: str,
            _parameters: object,
            _context: object,
            _executemany: bool,
        ) -> None:
            if statement.startswith("INSERT INTO event_outbox "):
                raise RuntimeError("outbox test failure")

        engine = database.engine.sync_engine
        event.listen(engine, "before_cursor_execute", reject_insert)
        try:
            with pytest.raises(RuntimeError, match="outbox test failure"):
                await handler.submit(
                    DownloadRequest(profile_id=profile.id, url=source)
                )
        finally:
            event.remove(engine, "before_cursor_execute", reject_insert)
        async with database.engine.connect() as connection:
            found = await connection.execute(
                select(col(DownloadJobTable.id)).where(
                    col(DownloadJobTable.profile_id) == profile.id,
                    col(DownloadJobTable.source_url) == source,
                )
            )
            assert found.scalar_one_or_none() is None
