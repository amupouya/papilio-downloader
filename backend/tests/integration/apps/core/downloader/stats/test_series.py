from collections.abc import AsyncGenerator
from datetime import datetime, timedelta

import pytest
from dishka import Provider, Scope, provide
from fastapi import FastAPI
from httpx import AsyncClient
from papilio.infra.db.connection import DBConnection
from papilio.infra.db.uow import PGUnitOfWork
from sqlalchemy import func, select

from src.apps.core.access.roles.app.interfaces.services import IRoleService
from src.apps.core.access.roles.domain.dtos.records import RoleCreate
from src.apps.core.access.users.app.interfaces.commands import (
    IUserCreateCommand,
)
from src.apps.core.access.users.domain.dtos.records import UserCreate
from src.apps.core.downloader.download.app.interfaces.downloads import (
    IDownload,
)
from src.apps.core.downloader.download.domain.results.files import (
    DownloadFailed,
    DownloadItem,
    DownloadStored,
)
from src.apps.core.downloader.handler.app.interfaces.jobs import (
    IDownloadJobRegistration,
    IDownloadJobRunner,
    IDownloadJobStatus,
)
from src.apps.core.downloader.handler.domain.dtos.requests import (
    DownloadRequest,
)
from src.apps.core.downloader.handler.domain.status import DownloadStatus
from src.apps.core.downloader.links.app.interfaces.redirects import (
    ILinkRedirect,
)
from src.apps.core.downloader.links.domain.errors import LinkError
from src.apps.core.downloader.links.domain.results.targets import LinkTarget
from src.apps.core.media.formats.domain.options import OutputFormat
from src.apps.core.users.profiles.app.interfaces.commands import IUserStart
from src.apps.core.users.profiles.domain.dtos.start import BotUserStart
from src.bootstrap.api import create_api_app
from src.settings.config import DownloaderSettings
from src.shared.media.errors import MediaSourceError

pytestmark = [pytest.mark.integration, pytest.mark.api]
PATH = "/admin/downloader/stats/series"


class Source:
    async def store(
        self,
        target: LinkTarget,
        *,
        download_id: int | None = None,
        output_format: OutputFormat = OutputFormat.ORIGINAL,
    ) -> AsyncGenerator[DownloadItem]:
        if target.identity == "ffffffffff3":
            yield DownloadFailed(1, "source_unavailable")
        else:
            yield DownloadStored(1, 11, 1024)
            if target.identity == "ffffffffff2":
                yield DownloadFailed(2, "source_unavailable")
            if target.identity == "ffffffffff5":
                raise MediaSourceError("source_interrupted")


class ShortLink:
    async def location(self, url: str) -> str:
        if not url.endswith("/test-success"):
            raise LinkError("short_link_unavailable")
        return "https://youtu.be/ffffffffff1"


class Fixtures(Provider):
    redirects = provide(
        ShortLink, provides=ILinkRedirect, scope=Scope.APP, override=True
    )
    download = provide(
        Source, provides=IDownload, scope=Scope.APP, override=True
    )


@pytest.fixture
def app(pg: DownloaderSettings) -> FastAPI:
    return create_api_app(pg, providers=[Fixtures()])


async def test_records_final_results_once_and_queries_utc_buckets(
    app: FastAPI, client: AsyncClient
) -> None:
    assert (await client.get(PATH)).status_code == 401
    container = app.state.dishka_container
    async with container() as scope:
        roles = await scope.get(IRoleService)
        role = await roles.create(
            RoleCreate(key="stats-admin", title="Statistics")
        )
        accounts = await scope.get(IUserCreateCommand)
        await accounts.create(
            UserCreate(
                first_name="Stats",
                last_name="Operator",
                role_id=role.id,
                mobile="09120000941",
                password="isolated-stats-admin-password",
            ),
            super_admin=True,
        )
        starts = await scope.get(IUserStart)
        user = await starts.register(
            BotUserStart(
                telegram_user_id=8_000_000_000_431, first_name="Stats"
            )
        )
        admissions = await scope.get(IDownloadJobRegistration)
        jobs = [
            await admissions.register(
                DownloadRequest(profile_id=user.id, url=url)
            )
            for url in (
                "https://bit.ly/test-success",
                "https://youtu.be/ffffffffff2",
                "https://youtu.be/ffffffffff3",
                "https://bit.ly/test-failed",
                "https://youtu.be/ffffffffff5",
            )
        ]
    runner = await container.get(IDownloadJobRunner)
    database = await container.get(DBConnection[PGUnitOfWork])
    async with database.engine.connect() as connection:
        start = await connection.scalar(select(func.clock_timestamp()))
        for job in jobs:
            await runner.run(job)
            await runner.run(job)
        end = await connection.scalar(select(func.clock_timestamp()))
    assert isinstance(start, datetime)
    assert isinstance(end, datetime)
    async with container() as scope:
        statuses = await scope.get(IDownloadJobStatus)
        interrupted = await statuses.find_owned(user.id, jobs[-1])
    assert interrupted is not None
    assert interrupted.status is DownloadStatus.PARTIAL
    assert interrupted.failure == "source_interrupted"
    assert interrupted.items == (
        {"position": 1, "file_id": 11, "channel": "youtube"},
    )

    authentication = await client.post(
        "/admin/auth/tokens",
        json={
            "mobile": "09120000941",
            "password": "isolated-stats-admin-password",
        },
    )
    assert authentication.status_code == 200
    access_token = authentication.json()["data"]["access_token"]
    headers = {"Authorization": f"Bearer {access_token}"}
    params = {
        "from_at": start.isoformat(),
        "to_at": end.isoformat(),
        "bucket": "hour",
    }
    response = await client.get(PATH, headers=headers, params=params)
    assert response.status_code == 200, response.text
    payload = response.json()
    rows = payload["data"]
    assert payload["meta"]["bucket"] == "hour"
    assert payload["meta"]["channel"] is None
    assert payload["meta"]["totals"] == {
        "jobs": 5,
        "stored_jobs": 1,
        "partial_jobs": 2,
        "failed_jobs": 2,
        "stored_files": 3,
        "stored_bytes": 3072,
    }
    source_params = {"from_at": start.isoformat(), "to_at": end.isoformat()}
    source_path = "/admin/downloader/stats/sources"
    source_response = await client.get(
        source_path, headers=headers, params=source_params
    )
    assert source_response.status_code == 200, source_response.text
    assert "sources" not in payload["meta"]
    source_rows = source_response.json()["data"]
    assert [row["channel"] for row in source_rows] == ["youtube", None]
    sources = {row["channel"]: row["totals"] for row in source_rows}
    assert sources[None] == {
        "jobs": 1,
        "stored_jobs": 0,
        "partial_jobs": 0,
        "failed_jobs": 1,
        "stored_files": 0,
        "stored_bytes": 0,
    }
    assert {row["channel"] for row in rows} == {None, "youtube"}
    youtube = [row for row in rows if row["channel"] == "youtube"]
    unknown = [row for row in rows if row["channel"] is None]
    assert sum(row["failed_jobs"] for row in unknown) == 1
    assert sum(row["stored_bytes"] for row in unknown) == 0
    assert all(
        datetime.fromisoformat(row["bucket_at"]).minute == 0 for row in rows
    )
    filtered = await client.get(
        PATH, headers=headers, params={**params, "channel": "youtube"}
    )
    assert filtered.json()["data"] == youtube
    assert filtered.json()["meta"]["totals"] == {
        "jobs": 4,
        "stored_jobs": 1,
        "partial_jobs": 2,
        "failed_jobs": 1,
        "stored_files": 3,
        "stored_bytes": 3072,
    }
    assert filtered.json()["meta"]["channel"] == "youtube"
    source_filtered = await client.get(
        source_path,
        headers=headers,
        params={**source_params, "channel": "youtube"},
    )
    assert source_filtered.json()["data"] == [
        {"channel": "youtube", "totals": sources["youtube"]}
    ]
    assert filtered.json()["meta"]["totals"] == sources["youtube"]
    empty = await client.get(
        PATH, headers=headers, params={**params, "channel": "instagram"}
    )
    assert empty.json()["data"] == []
    source_empty = await client.get(
        source_path,
        headers=headers,
        params={**source_params, "channel": "instagram"},
    )
    assert source_empty.json()["data"] == []
    assert set(empty.json()["meta"]["totals"].values()) == {0}
    invalid = await client.get(
        PATH,
        headers=headers,
        params={**params, "to_at": (start + timedelta(days=8)).isoformat()},
    )
    assert invalid.status_code == 400
