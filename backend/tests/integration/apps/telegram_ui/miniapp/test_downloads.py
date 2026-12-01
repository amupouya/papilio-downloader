from asyncio import gather
from hmac import digest
from json import dumps
from os import environ
from time import time
from urllib.parse import urlencode

import pytest
from dishka import Provider, Scope, provide
from httpx import ASGITransport, AsyncClient
from papilio.infra.db.connection import DBConnection
from papilio.infra.db.uow import PGUnitOfWork
from papilio.utils.dates import utc_now
from sqlalchemy import delete
from sqlmodel import col

from src.apps.core.downloader.download.app.interfaces.formats import (
    IDownloadFormatInspection,
)
from src.apps.core.downloader.download.domain.models.formats import (
    DownloadFormatInspection,
)
from src.apps.core.media.formats.domain.enums.format import OutputFormat
from src.apps.core.users.profiles.app.interfaces.writes import IUserStart
from src.apps.core.users.profiles.domain.dtos.start import BotUserStart
from src.apps.telegram.audience.memberships.app.interfaces.memberships import (
    ITelegramMemberships,
)
from src.apps.telegram.audience.memberships.domain.models.access import (
    PromotionMembership,
)
from src.apps.telegram.audience.promotions.domain.models.db import (
    TelegramPromotionModel,
)
from src.apps.telegram.connections.bots.app.interfaces.accounts import (
    ITelegramAccountGateway,
)
from src.apps.telegram.connections.bots.domain.models.accounts import (
    TelegramBotAccess,
    TelegramBotIdentity,
    TelegramBotIdentityCheck,
)
from src.apps.telegram_ui.deliveries.infra.pg.tables import (
    TelegramDeliveryTable,
)
from src.apps.telegram_ui.interaction.app.interfaces.views import (
    ITelegramSearch,
)
from src.apps.telegram_ui.interaction.domain.enums.search import (
    SearchFailure,
    SearchSource,
)
from src.apps.telegram_ui.interaction.domain.models.search import SearchResult
from src.bootstrap.api import create_api_app
from src.settings.config import DownloaderSettings, NatsConfig

from ...telegram.conftest import prepare_bot

pytestmark = pytest.mark.integration


def launch(token: str, user_id: int, age: int = 0) -> str:
    fields = {
        "auth_date": str(int(time()) - age),
        "query_id": "isolated-instance",
        "user": dumps(
            {"id": user_id, "first_name": "Reader"}, separators=(",", ":")
        ),
    }
    canonical = "\n".join(
        f"{key}={value}" for key, value in sorted(fields.items())
    )
    secret = digest(b"WebAppData", token.encode(), "sha256")
    fields["hash"] = digest(secret, canonical.encode(), "sha256").hex()
    return urlencode(fields)


async def test_mini_app_uses_bot_bound_identity_and_shared_admission(
    pg: DownloaderSettings,
) -> None:
    token = "123456841:mini-app-test-token"
    other_token = "123456842:mini-app-second-token"
    user_id, other_user_id = 671123941, 671123942
    source_url = "https://youtu.be/abcdefghijk"
    blocked = True
    rechecks: list[bool] = []

    class Accounts:
        async def identify(
            self, access: TelegramBotAccess
        ) -> TelegramBotIdentityCheck:
            telegram_id = int(access.token.get_secret_value().split(":")[0])
            return TelegramBotIdentityCheck(
                TelegramBotIdentity(telegram_id, "Test bot", None), None
            )

        async def owner_premium(
            self, access: TelegramBotAccess
        ) -> bool | None:
            return None

    class Memberships:
        async def check(
            self, bot_id: int, telegram_user_id: int, *, refresh: bool = False
        ) -> PromotionMembership:
            assert telegram_user_id == user_id
            if refresh:
                rechecks.append(blocked)
            return PromotionMembership(
                missing=(
                    TelegramPromotionModel(
                        bot_id=bot_id,
                        chat_id=-1001231231231,
                        title="Sponsor",
                        username="sponsor",
                        banner_url="https://example.test/banner.png",
                        active=True,
                        active_since=utc_now(),
                    ),
                )
                if blocked
                else ()
            )

    class Search:
        async def find(
            self, source: SearchSource, text: str
        ) -> tuple[SearchResult, ...] | SearchFailure:
            assert text == "demo"
            if source is SearchSource.YOUTUBE:
                result: tuple[SearchResult, ...] | SearchFailure = (
                    SearchResult("Video", source_url, duration_seconds=20),
                )
            elif source is SearchSource.PINTEREST:
                result = SearchFailure.UNAVAILABLE
            else:
                result = ()
            return result

    class FormatInspection:
        async def inspect_text(self, text: str) -> DownloadFormatInspection:
            assert text == source_url
            return DownloadFormatInspection(
                choices=(
                    OutputFormat.ORIGINAL,
                    OutputFormat.VIDEO_720,
                    OutputFormat.AUDIO,
                ),
                resolutions=(720,),
                status="available",
            )

    class Fixtures(Provider):
        formats = provide(
            FormatInspection,
            provides=IDownloadFormatInspection,
            scope=Scope.REQUEST,
            override=True,
        )
        bots = provide(
            Accounts,
            provides=ITelegramAccountGateway,
            scope=Scope.APP,
            override=True,
        )
        memberships = provide(
            Memberships,
            provides=ITelegramMemberships,
            scope=Scope.REQUEST,
            override=True,
        )
        search = provide(
            Search, provides=ITelegramSearch, scope=Scope.APP, override=True
        )

    server = environ.get("PAPILIO_TEST_NATS_URL")
    if not server:
        pytest.skip("Requires isolated JetStream")
    pg.nats = NatsConfig(servers=[server])
    app = create_api_app(pg, providers=(Fixtures(),))
    async with (
        app.router.lifespan_context(app),
        AsyncClient(
            transport=ASGITransport(app=app), base_url="http://test"
        ) as client,
    ):
        bot_id = await prepare_bot(app, token)
        other_bot_id = await prepare_bot(app, other_token)
        async with app.state.dishka_container() as scope:
            users = await scope.get(IUserStart)
            owner = await users.register(
                BotUserStart(telegram_user_id=user_id, first_name="Reader")
            )
            await users.register(
                BotUserStart(
                    telegram_user_id=other_user_id, first_name="Other"
                )
            )

        base = f"/telegram/bots/{bot_id}/mini-app"
        other_base = f"/telegram/bots/{other_bot_id}/mini-app"
        signed = launch(token, user_id)
        for invalid in (
            signed.replace("Reader", "Different"),
            launch(token, user_id, age=400),
        ):
            rejected = await client.post(
                f"{base}/session", json={"init_data": invalid}
            )
            assert rejected.status_code == 401, rejected.text
        assert (
            await client.post(
                f"{other_base}/session", json={"init_data": signed}
            )
        ).status_code == 401
        assert (
            await client.post(
                f"{base}/session",
                json={"init_data": launch(token, user_id + 5)},
            )
        ).status_code == 403
        async with app.state.dishka_container() as scope:
            users = await scope.get(IUserStart)
            await users.observe(
                BotUserStart(
                    telegram_user_id=user_id + 5, first_name="Group user"
                )
            )
        group_session = await client.post(
            f"{base}/session", json={"init_data": launch(token, user_id + 5)}
        )
        assert group_session.status_code == 403
        assert (
            group_session.json()["error"]["message_code"]
            == "mini_app_start_required"
        )

        async def authorize(data: str) -> dict[str, str]:
            response = await client.post(
                f"{base}/session", json={"init_data": data}
            )
            assert response.status_code == 200, response.text
            assert response.headers["Cache-Control"] == "no-store"
            return {
                "Authorization": f"Bearer {response.json()['data']['token']}"
            }

        auth = await authorize(signed)
        other_user = await authorize(launch(token, other_user_id))
        query = {"source": "youtube", "query": "demo"}
        assert (
            await client.get(
                f"{other_base}/search", headers=auth, params=query
            )
        ).status_code == 401
        assert (
            await client.get(f"{base}/search", params=query)
        ).status_code == 401
        search = await client.get(f"{base}/search", headers=auth, params=query)
        assert search.status_code == 200, search.text
        assert search.json()["data"][0]["url"] == source_url
        empty = await client.get(
            f"{base}/search",
            headers=auth,
            params={**query, "source": "soundcloud"},
        )
        assert empty.status_code == 200
        assert empty.json()["data"] == []
        unavailable = await client.get(
            f"{base}/search",
            headers=auth,
            params={**query, "source": "pinterest"},
        )
        assert unavailable.status_code == 502

        formats = f"{base}/formats/inspections"
        assert (
            await client.post(formats, json={"text": source_url})
        ).status_code == 401
        inspected = await client.post(
            formats, headers=auth, json={"text": source_url}
        )
        assert inspected.status_code == 200, inspected.text
        assert inspected.json()["data"] == {
            "choices": ["original", "v720", "audio"],
            "resolutions": [720],
            "status": "available",
        }
        preference = f"{base}/formats/preference"
        assert (await client.get(preference, headers=auth)).json()["data"][
            "output_format"
        ] == "original"
        preferred = await client.put(
            preference, headers=auth, json={"output_format": "a192"}
        )
        assert preferred.status_code == 200, preferred.text
        assert (await client.get(preference, headers=auth)).json()["data"][
            "output_format"
        ] == "a192"
        assert (await client.get(preference, headers=other_user)).json()[
            "data"
        ]["output_format"] == "original"
        assert (
            await client.get(
                preference.replace(base, other_base), headers=auth
            )
        ).status_code == 401

        url = f"{base}/downloads"
        data = {"request_id": 1101, "text": source_url}
        membership = await client.post(url, headers=auth, json=data)
        assert membership.status_code == 403, membership.text
        assert membership.json()["data"]["membership"]["missing"] == [
            {
                "title": "Sponsor",
                "url": "https://t.me/sponsor",
                "banner_url": "https://example.test/banner.png",
            }
        ]
        blocked = False
        refreshed = await client.post(
            f"{base}/membership/checks", headers=auth
        )
        assert refreshed.status_code == 200, refreshed.text
        assert refreshed.json()["data"]["allowed"] is True
        assert rechecks == [False]
        first, replay = await gather(
            client.post(url, headers=auth, json=data),
            client.post(url, headers=auth, json=data),
        )
        assert first.status_code == replay.status_code == 202, first.text
        assert first.json() == replay.json()
        item = first.json()["data"]
        assert item["accepted"] == 1 and item["rejected"] == 0
        state_url = f"{url}/{item['id']}"
        assert (
            await client.get(state_url, headers=other_user)
        ).status_code == 404
        state = await client.get(state_url, headers=auth)
        assert state.status_code == 200, state.text
        (job_id,) = state.json()["data"]["job_ids"]
        progress = await client.get(
            f"{state_url}/jobs/{job_id}/process", headers=auth
        )
        assert progress.json()["data"] == {
            "id": job_id,
            "status": "ready",
            "position": None,
            "complete_in": None,
        }
        assert (
            await client.get(
                f"{state_url}/jobs/{job_id + 1}/process", headers=auth
            )
        ).status_code == 404

        job_url = f"{state_url}/jobs/{job_id}"
        assert (
            await client.delete(job_url, headers=other_user)
        ).status_code == 404
        assert (await client.delete(job_url, headers=auth)).status_code == 204
        assert (await client.delete(job_url, headers=auth)).status_code == 409
        cancelled = await client.get(f"{job_url}/process", headers=auth)
        assert cancelled.json()["data"]["status"] == "cancelled"
        database = await app.state.dishka_container.get(
            DBConnection[PGUnitOfWork]
        )
        async with database.engine.begin() as connection:
            await connection.execute(
                delete(TelegramDeliveryTable).where(
                    col(TelegramDeliveryTable.id) == item["id"],
                    col(TelegramDeliveryTable.profile_id) == owner.id,
                )
            )
