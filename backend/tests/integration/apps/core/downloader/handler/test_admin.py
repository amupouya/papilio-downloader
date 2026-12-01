from asyncio import sleep, timeout
from os import environ

import pytest
from dishka import Provider, Scope, provide
from httpx import ASGITransport, AsyncClient

from src.apps.core.access.roles.app.interfaces.services import IRoleService
from src.apps.core.access.roles.domain.dtos.crud import RoleCreate
from src.apps.core.access.users.app.interfaces.writes import IUserCreateService
from src.apps.core.access.users.domain.dtos.crud import UserCreate
from src.apps.core.downloader.handler.app.interfaces.jobs import (
    IDownloadJobStatus,
)
from src.apps.core.downloader.handler.domain.enums.status import DownloadStatus
from src.apps.core.downloader.links.app.interfaces.redirects import (
    ILinkRedirect,
)
from src.apps.core.downloader.links.domain.errors import LinkError
from src.apps.core.users.profiles.app.interfaces.writes import IUserStart
from src.apps.core.users.profiles.domain.dtos.start import BotUserStart
from src.bootstrap.api import create_api_app
from src.bootstrap.events import create_events_app
from src.settings.config import DownloaderSettings, NatsConfig

pytestmark = [pytest.mark.integration, pytest.mark.api]
ROOT = "/admin/downloader/jobs"


async def test_admin_admission_defers_short_links_and_reports_queue_status(
    pg: DownloaderSettings,
) -> None:
    server = environ.get("PAPILIO_TEST_NATS_URL")
    if server is None:
        pytest.skip(
            "Set PAPILIO_TEST_NATS_URL to an isolated JetStream server"
        )
    pg.nats = NatsConfig(servers=[server])

    short = "https://t.co/expired"
    calls: list[str] = []

    class Redirects:
        async def location(self, url: str) -> str:
            calls.append(url)
            raise LinkError("short_link_unavailable")

    class Fixtures(Provider):
        redirect = provide(
            Redirects, provides=ILinkRedirect, scope=Scope.APP, override=True
        )

    app = create_api_app(pg, providers=(Fixtures(),))
    mobile = "09120000701"
    password = "isolated-downloader-admin-password"
    async with (
        app.router.lifespan_context(app),
        AsyncClient(
            transport=ASGITransport(app=app), base_url="http://test"
        ) as client,
    ):
        assert (
            await client.post(ROOT, json={"profile_id": 42, "url": short})
        ).status_code == 401
        container = app.state.dishka_container
        async with container() as request:
            roles = await request.get(IRoleService)
            role = await roles.create(
                RoleCreate(key="jobs-admin", title="Jobs Admin")
            )
            operators = await request.get(IUserCreateService)
            await operators.create(
                UserCreate(
                    first_name="Jobs",
                    last_name="Admin",
                    role_id=role.id,
                    mobile=mobile,
                    password=password,
                ),
                super_admin=True,
            )
            starts = await request.get(IUserStart)
            owner = await starts.register(
                BotUserStart(telegram_user_id=67532301, first_name="Owner")
            )
            other = await starts.register(
                BotUserStart(telegram_user_id=67532302, first_name="Other")
            )
        auth = await client.post(
            "/admin/auth/tokens", json={"mobile": mobile, "password": password}
        )
        assert auth.status_code == 200, auth.text
        headers = {
            "Authorization": f"Bearer {auth.json()['data']['access_token']}"
        }
        await _verify_companion_routes(client, headers)
        invalid = await client.post(
            ROOT,
            headers=headers,
            json={"profile_id": owner.id, "url": "http://127.0.0.1/file"},
        )
        assert invalid.status_code == 400
        accepted = await client.post(
            ROOT, headers=headers, json={"profile_id": owner.id, "url": short}
        )
        assert accepted.status_code == 202, accepted.text
        assert calls == []
        assert accepted.json()["success"] is True
        result = accepted.json()["data"]
        assert set(result) == {"id"}
        download_id = result["id"]
        params = {"profile_id": owner.id}
        assert "Location" not in accepted.headers
        item = await client.get(
            f"{ROOT}/{download_id}", headers=headers, params=params
        )
        assert item.status_code == 200
        assert item.json()["data"] == {
            "id": download_id,
            "status": "ready",
            "items": [],
            "failure": None,
        }
        history = f"/admin/bot-users/{owner.id}/downloads"
        listing = await client.get(history, headers=headers)
        assert listing.status_code == 200, listing.text
        assert download_id in [item["id"] for item in listing.json()["data"]]
        meta = listing.json()["meta"]
        assert meta["pager"]["total_items"] == 1
        [status] = meta["filters"]
        assert status["key"] == "status"
        assert "ready" in {item["id"] for item in status["options"]}
        empty = await client.get(
            history, headers=headers, params={"status": "cancelled"}
        )
        assert empty.json()["data"] == []
        assert empty.json()["meta"]["filters"] == meta["filters"]
        foreign_jobs = await client.get(
            f"/admin/bot-users/{other.id}/downloads",
            headers=headers,
            params={"profile_id": owner.id},
        )
        assert foreign_jobs.json()["data"] == []
        assert foreign_jobs.json()["meta"]["pager"]["total_items"] == 0
        assert (
            await client.get(
                f"{ROOT}/{download_id}",
                headers=headers,
                params={"profile_id": other.id},
            )
        ).status_code == 404
        lookup = await client.get(
            f"{ROOT}/batch",
            headers=headers,
            params={**params, "ids": [download_id, 42]},
        )
        assert [item["id"] for item in lookup.json()["data"]] == [download_id]
        text = await client.post(
            f"{ROOT}/text",
            headers=headers,
            json={
                "profile_id": owner.id,
                "text": "https://www.youtube.com/watch?v=abc",
            },
        )
        assert text.status_code == 400
        assert text.json()["data"][0]["download_id"] is None
        spare = await client.post(
            ROOT,
            headers=headers,
            json={"profile_id": owner.id, "url": "https://t.co/cancelled"},
        )
        assert spare.status_code == 202
        public_path = f"/downloader/jobs/{download_id}/process"
        admin_path = f"{ROOT}/{download_id}/process"
        assert (await client.get(public_path)).status_code == 401
        admin_process = await client.get(
            admin_path, headers=headers, params=params
        )
        assert admin_process.json()["data"] == {
            "id": download_id,
            "status": "ready",
            "items": [],
            "failure": None,
            "progress": None,
            "complete_in": None,
        }
        grant = await client.post(
            f"{admin_path}/access", headers=headers, params=params
        )
        assert grant.status_code == 200, grant.text
        bearer = {"Authorization": f"Bearer {grant.json()['data']['token']}"}
        public_process = await client.get(public_path, headers=bearer)
        assert public_process.json()["data"] == {
            "id": download_id,
            "status": "ready",
            "position": None,
            "complete_in": None,
        }
        assert (
            await client.get(admin_path, headers=bearer, params=params)
        ).status_code == 401
        spare_path = f"/downloader/jobs/{spare.json()['data']['id']}/process"
        assert (
            await client.get(spare_path, headers=bearer)
        ).status_code == 401
        assert (
            await client.post(
                f"{admin_path}/access",
                headers=headers,
                params={"profile_id": other.id},
            )
        ).status_code == 404
        queue = f"{ROOT}/{spare.json()['data']['id']}/queue"
        cancelled = await client.delete(queue, headers=headers, params=params)
        assert cancelled.status_code == 204
        replay = await client.post(queue, headers=headers, params=params)
        assert replay.status_code == 409
    worker = create_events_app(pg, providers=(Fixtures(),))
    try:
        await worker.start()
        async with timeout(6):
            while True:
                async with worker.container() as scope:
                    status = await scope.get(IDownloadJobStatus)
                    stored = await status.find_owned(owner.id, download_id)
                if (
                    stored is not None
                    and stored.status is DownloadStatus.FAILED
                ):
                    break
                await sleep(0.05)
        assert stored.failure == "short_link_unavailable"
        assert calls == [short]
    finally:
        await worker.stop()


async def _verify_companion_routes(
    client: AsyncClient, headers: dict[str, str]
) -> None:
    links = "/admin/downloader/links"
    source = "https://files.example.org/file?signature=never-echo-this"
    inspected = await client.post(
        f"{links}/inspections", headers=headers, json={"url": source}
    )
    assert inspected.status_code == 200, inspected.text
    assert inspected.json()["data"]["channel"] == "ph"
    assert "url" not in inspected.json()["data"]
    assert "never-echo-this" not in inspected.text
    scanned = await client.post(
        f"{links}/scans",
        headers=headers,
        json={"text": f"{source} https://www.youtube.com/watch?v=abc"},
    )
    assert scanned.status_code == 200, scanned.text
    first, second = scanned.json()["data"]
    assert first["offset"] == 0 and first["target"]["operation"] == "probe"
    assert second["error"] == "invalid_source_identity"
    assert "never-echo-this" not in scanned.text

    cookies = "/admin/downloader/credentials/youtube"
    secret = "secret-cookie-value"
    invalid = await client.put(
        cookies, headers=headers, json={"source": secret}
    )
    assert invalid.status_code == 400 and secret not in invalid.text
    valid = await client.put(
        cookies,
        headers=headers,
        json={
            "source": "# Netscape HTTP Cookie File\n"
            f".youtube.com\tTRUE\t/\tTRUE\t0\tTEST\t{secret}\n"
        },
    )
    assert valid.status_code == 200, valid.text
    assert set(valid.json()["data"]) == {"id"}
    assert secret not in valid.text
    status = await client.get(cookies, headers=headers)
    assert status.status_code == 200
    assert status.json()["data"] == {"registered": True}
    assert secret not in status.text
