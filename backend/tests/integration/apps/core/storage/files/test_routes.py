"""Exercise the copied storage feature through native HTTP and SDK paths."""

from collections.abc import AsyncIterator
from hashlib import sha256
from pathlib import Path
from typing import cast
from unittest.mock import AsyncMock

import pytest
from anyio.streams.file import FileReadStream
from dishka import AsyncContainer
from fastapi import FastAPI
from httpx import AsyncClient
from papilio.infra.db.connection import DBConnection
from papilio.infra.db.uow import PGUnitOfWork
from sqlalchemy import delete

from src.apps.core.access.auth.domain.enums.permissions import AdminPermission
from src.apps.core.access.roles.app.interfaces.services import (
    IRoleScopeService,
    IRoleService,
)
from src.apps.core.access.roles.domain.dtos.records import RoleCreate
from src.apps.core.access.roles.domain.dtos.role_scopes import RoleScopeCreate
from src.apps.core.access.scopes.app.interfaces.services import IScopeService
from src.apps.core.access.scopes.domain.dtos.records import ScopeCreate
from src.apps.core.access.users.app.interfaces.writes import IUserCreateService
from src.apps.core.access.users.domain.dtos.records import UserCreate
from src.apps.core.storage.configs.infra.pg.tables import StorageConfigTable
from src.apps.core.storage.files.app.interfaces.progress import (
    IFileTransferObserver,
)
from src.apps.core.storage.files.app.interfaces.services import (
    IFileContentService,
    IFileService,
)
from src.apps.core.storage.files.app.interfaces.uploads import (
    IFileUpload,
    IStreamingFileUpload,
)
from src.apps.core.storage.files.domain.dtos.uploads import FileUpload
from src.apps.core.storage.providers.domain.dtos.configs import S3Config
from src.settings.config import DownloaderSettings

from .conftest import S3Peer

pytestmark = pytest.mark.integration
CONFIG = "/admin/storage/config"
FILES = "/admin/storage/files"
PROVIDERS = "/admin/storage/providers"


@pytest.fixture
def pg(pg: DownloaderSettings, tmp_path: Path) -> DownloaderSettings:
    pg.storage.path = str(tmp_path / "media")
    pg.storage.temp_dir = str(tmp_path / "staging")
    pg.storage.max_file_size = 1024
    return pg


async def test_storage_authorization(client: AsyncClient) -> None:
    for path in (CONFIG, FILES, PROVIDERS):
        assert (await client.get(path)).status_code == 401


async def test_local_and_s3(
    app: FastAPI,
    client: AsyncClient,
    tmp_path: Path,
    s3_config: S3Config,
    s3_peer: S3Peer,
) -> None:
    password = "isolated-storage-operator-password"
    container = cast(AsyncContainer, app.state.dishka_container)
    database = await container.get(DBConnection[PGUnitOfWork])
    async with database.engine.begin() as connection:
        await connection.execute(delete(StorageConfigTable))
    async with container() as scope:
        roles = await scope.get(IRoleService)
        role = await roles.create(
            RoleCreate(key="storage-test", title="Storage Operator")
        )
        role_id = role.id
        users = await scope.get(IUserCreateService)
        user = await users.create(
            UserCreate(
                first_name="Storage",
                last_name="Operator",
                role_id=role_id,
                mobile="09120000076",
                password=password,
            ),
            super_admin=False,
        )
        mobile = user.mobile
    token = await client.post(
        "/admin/auth/tokens", json={"mobile": mobile, "password": password}
    )
    assert token.status_code == 200
    headers = {
        "Authorization": f"Bearer {token.json()['data']['access_token']}",
        "Accept-Encoding": "identity",
    }
    assert (await client.get(CONFIG, headers=headers)).status_code == 403

    async with container() as scope:
        scopes = await scope.get(IScopeService)
        storage = await scopes.create(
            ScopeCreate(key="storage", title="Storage")
        )
        grants = await scope.get(IRoleScopeService)
        await grants.create(
            role_id,
            RoleScopeCreate(
                scope_id=storage.id,
                permissions=AdminPermission.READ
                | AdminPermission.CREATE
                | AdminPermission.UPDATE
                | AdminPermission.DELETE,
            ),
        )

    assert (await client.get(CONFIG, headers=headers)).status_code == 404
    selected = await client.put(
        CONFIG, headers=headers, json={"backend": "local"}
    )
    assert selected.status_code == 200, selected.text
    assert selected.json()["data"]["backend"] == "local"

    uploads = await container.get(IFileUpload)
    data = FileUpload(
        original_name="example.bin", mime_type="application/octet-stream"
    )
    original = tmp_path / "example.bin"
    payload = b"local contents"
    original.write_bytes(payload)
    async with await FileReadStream.from_path(original) as source:
        local = await uploads.upload(source, data, max_bytes=1024)
    assert local.url == f"{FILES}/{local.file.id}/content"
    async with container() as scope:
        contents = await scope.get(IFileContentService)
        files = await scope.get(IFileService)
        local_content = await contents.get_by_id(local.file.content_id)
        assert await files.find_id_by_url(local.url) == local.file.id
        assert (
            await files.find_id_by_url(f"https://other.test{local.url}")
            is None
        )
    stored_bytes = Path(local_content.storage_key).read_bytes()
    assert payload not in stored_bytes
    assert local_content.sha256 == sha256(stored_bytes).hexdigest()
    download = await client.get(
        f"{FILES}/{local.file.id}/content", headers=headers
    )
    assert download.status_code == 200, download.text
    assert download.content == payload
    assert download.headers["x-content-type-options"] == "nosniff"
    assert download.headers["content-length"] == str(len(payload))

    async def oversized() -> AsyncIterator[bytes]:
        yield bytes(1024)
        yield b"!"

    invalid = await client.post(
        FILES,
        headers=headers,
        params=data.model_dump(),
        content=oversized(),
    )
    assert invalid.status_code == 413

    provider = await client.post(
        PROVIDERS,
        headers=headers,
        json={
            "key": "s3-test",
            "title": "S3 Test Provider",
            "config": s3_config.model_dump(mode="json"),
        },
    )
    assert provider.status_code == 201, provider.text
    provider_id = provider.json()["data"]["id"]
    config = await client.get(
        f"{PROVIDERS}/{provider_id}/config", headers=headers
    )
    assert config.status_code == 200
    assert config.json()["data"]["config"]["has_aws_secret_access_key"] is True
    assert s3_config.aws_secret_access_key not in config.text
    active = await client.patch(
        f"{PROVIDERS}/{provider_id}/activity",
        headers=headers,
        json={"is_active": True},
    )
    assert active.status_code == 200, active.text
    selected = await client.put(
        CONFIG, headers=headers, json={"backend": "s3"}
    )
    assert selected.status_code == 200, selected.text

    copied = await client.post(
        FILES, headers=headers, params=data.model_dump(), content=payload
    )
    assert copied.status_code == 201, copied.text
    assert copied.json()["data"]["content_id"] == local.file.content_id
    assert copied.json()["data"]["id"] != local.file.id

    remote_payload = b"S3 contents"
    remote = await client.post(
        FILES,
        headers=headers,
        params=data.model_dump(),
        content=remote_payload,
    )
    assert remote.status_code == 201, remote.text
    remote_record = remote.json()["data"]
    remote_id = remote_record["id"]
    async with container() as scope:
        contents = await scope.get(IFileContentService)
        remote_content = await contents.get_by_id(remote_record["content_id"])
    object_path = f"/{s3_config.bucket}/{remote_content.storage_key}"
    remote_bytes = s3_peer.path(object_path).read_bytes()
    assert remote_payload not in remote_bytes
    assert remote_content.sha256 == sha256(remote_bytes).hexdigest()
    assert s3_peer.content_types[object_path] == "application/octet-stream"
    download = await client.get(
        f"{FILES}/{remote_id}/content", headers=headers
    )
    assert download.status_code == 200, download.text
    assert download.content == remote_payload

    streaming = await container.get(IStreamingFileUpload)
    observer = AsyncMock(spec=IFileTransferObserver)
    streamed_payload = b"streamed multipart payload"
    original.write_bytes(streamed_payload)
    async with await FileReadStream.from_path(original) as source:
        streamed = await streaming.upload(
            source, data, max_bytes=1024, observer=observer
        )
    observer.source_finished.assert_awaited_once()
    observer.uploaded.assert_awaited_once_with(len(streamed_payload))
    restored = await client.get(streamed.url, headers=headers)
    assert restored.content == streamed_payload
    async with await FileReadStream.from_path(original) as source:
        reused = await streaming.upload(
            source, data, max_bytes=1024, observer=observer
        )
    assert reused.file.id != streamed.file.id
    assert reused.file.content_id == streamed.file.content_id
    assert s3_peer.aborted.is_set()
    assert not s3_peer.parts

    rows = await client.get(
        FILES, headers=headers, params={"content_id": local.file.content_id}
    )
    assert rows.json()["meta"]["total_items"] == 2
    assert not list((tmp_path / "staging").iterdir())
