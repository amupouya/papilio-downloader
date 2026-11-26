from datetime import UTC, datetime

import pytest
from dishka import AsyncContainer
from fastapi import FastAPI
from httpx import AsyncClient

from src.apps.core.access.auth.domain.enums.permissions import AdminPermission
from src.apps.core.access.roles.app.interfaces.services import (
    IRoleScopeService,
    IRoleService,
)
from src.apps.core.access.roles.domain.dtos.records import RoleCreate
from src.apps.core.access.roles.domain.dtos.role_scopes import RoleScopeCreate
from src.apps.core.access.scopes.app.interfaces.services import IScopeService
from src.apps.core.access.scopes.domain.dtos.records import ScopeCreate
from src.apps.core.access.users.app.interfaces.commands import (
    IUserCreateCommand,
)
from src.apps.core.access.users.domain.dtos.records import UserCreate
from src.apps.core.users.profiles.app.interfaces.commands import IUserStart
from src.apps.core.users.profiles.domain.dtos.start import BotUserStart
from src.apps.core.users.stats.app.interfaces.commands import (
    IConfirmedDownloads,
)
from src.apps.core.users.stats.domain.dtos.downloads import ConfirmedDownload
from src.shared.enums.channels import DownloadChannel

pytestmark = [pytest.mark.integration, pytest.mark.api]
ROOT = "/admin/bot-users"


async def test_admin_search_and_reports(
    app: FastAPI, client: AsyncClient
) -> None:
    assert (await client.get(ROOT)).status_code == 401
    assert (await client.get(f"{ROOT}/stats")).status_code == 401
    container: AsyncContainer = app.state.dishka_container
    async with container() as request:
        roles = await request.get(IRoleService)
        role = await roles.create(
            RoleCreate(key="users-reader", title="User Reader")
        )
        accounts = await request.get(IUserCreateCommand)
        await accounts.create(
            UserCreate(
                first_name="Bot",
                last_name="Operator",
                role_id=role.id,
                mobile="09120000087",
                password="bot-users-integration-password",
            ),
            super_admin=False,
        )
        start = await request.get(IUserStart)
        ali = await start.register(
            BotUserStart(
                telegram_user_id=8_000_000_000_040,
                first_name="علي",
                last_name="كاظمی",
                username="ali_k",
            )
        )
        other = await start.register(
            BotUserStart(
                telegram_user_id=8_000_000_000_041,
                first_name="علی",
                last_name="رضایی",
                username="alixk",
            )
        )
        confirmed = await request.get(IConfirmedDownloads)
        assert await confirmed.record(
            ConfirmedDownload(
                delivery_id=4201,
                profile_id=ali.id,
                channel=DownloadChannel.INSTAGRAM,
                size_bytes=120,
                count=3,
                confirmed_at=datetime.now(UTC),
            )
        )

    assert 1_000_000_000 <= ali.id <= 9_999_999_999
    assert other.id != ali.id
    token = await client.post(
        "/admin/auth/tokens",
        json={
            "mobile": "09120000087",
            "password": "bot-users-integration-password",
        },
    )
    assert token.status_code == 200, token.text
    headers = {
        "Authorization": f"Bearer {token.json()['data']['access_token']}"
    }
    assert (await client.get(ROOT, headers=headers)).status_code == 403
    assert (
        await client.get(f"{ROOT}/{ali.id}/totals", headers=headers)
    ).status_code == 403
    async with container() as request:
        scopes = await request.get(IScopeService)
        scope = await scopes.create(
            ScopeCreate(key="bot-users", title="Bot Users")
        )
        grants = await request.get(IRoleScopeService)
        await grants.create(
            role.id,
            RoleScopeCreate(
                scope_id=scope.id, permissions=AdminPermission.READ
            ),
        )

    for term in ("  علی   کاظمی  ", "@ALI_", "۸۰۰۰۰۰۰۰۰۰۰۴۰", str(ali.id)):
        response = await client.get(ROOT, params={"q": term}, headers=headers)
        assert response.status_code == 200, response.text
        assert [row["id"] for row in response.json()["data"]] == [ali.id]
        assert response.json()["meta"]["total_items"] == 1

    pages = [
        await client.get(
            ROOT,
            params={"q": "علی", "page": page, "per_page": 1},
            headers=headers,
        )
        for page in (1, 2, 3)
    ]
    assert all(response.status_code == 200 for response in pages)
    assert all(
        response.json()["meta"]["total_items"] == 2 for response in pages
    )
    assert {
        pages[0].json()["data"][0]["id"],
        pages[1].json()["data"][0]["id"],
    } == {ali.id, other.id}
    assert pages[2].json()["data"] == []

    batch = await client.get(
        f"{ROOT}/batch", params={"ids": [ali.id, 999]}, headers=headers
    )
    assert batch.status_code == 200, batch.text
    assert [row["id"] for row in batch.json()["data"]] == [ali.id]
    assert (
        await client.get(f"{ROOT}/999", headers=headers)
    ).status_code == 404
    assert (await client.get(f"{ROOT}/{ali.id}", headers=headers)).json()[
        "data"
    ]["id"] == ali.id

    totals = await client.get(f"{ROOT}/{ali.id}/totals", headers=headers)
    assert totals.status_code == 200, totals.text
    assert totals.json()["data"] == {
        "profile_id": ali.id,
        "download_count": 3,
        "download_bytes": 120,
    }
    batch_totals = await client.get(
        f"{ROOT}/totals/batch",
        params={"profile_ids": [ali.id, other.id]},
        headers=headers,
    )
    assert batch_totals.status_code == 200, batch_totals.text
    assert {
        row["profile_id"]: row["download_count"]
        for row in batch_totals.json()["data"]
    } == {ali.id: 3, other.id: 0}

    stats = await client.get(
        f"{ROOT}/stats", params={"channel": "instagram"}, headers=headers
    )
    assert stats.status_code == 200, stats.text
    assert len(stats.json()["data"]) == 1
    assert stats.json()["data"][0]["channel"] == "instagram"
    own = await client.get(f"{ROOT}/{ali.id}/stats", headers=headers)
    assert own.status_code == 200, own.text
    assert own.json()["data"] == [
        {"channel": "instagram", "download_count": 3, "download_bytes": 120}
    ]
    assert (
        await client.get(f"{ROOT}/999/stats", headers=headers)
    ).status_code == 404
    invalid = await client.get(
        f"{ROOT}/stats", params={"channel": "unknown"}, headers=headers
    )
    assert invalid.status_code == 422
