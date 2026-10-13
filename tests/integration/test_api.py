import os
from uuid import uuid4

import httpx
import pytest
from papilio.api.application import create_app

from src.config.providers import infrastructure_providers
from src.config.settings import load_settings

pytestmark = pytest.mark.integration


async def test_native_router_authentication_and_idempotency():
    dsn = os.getenv("PD_TEST_DATABASE_URL")
    if not dsn:
        pytest.skip("Set PD_TEST_DATABASE_URL for an isolated MySQL database")
    assert dsn.endswith("/downloader_test")
    settings = load_settings()
    assert settings.db is not None
    settings = settings.model_copy(
        update={
            "db": settings.db.model_copy(update={"dsn": dsn}),
        }
    )
    app = create_app(
        settings,
        providers=infrastructure_providers(settings),
        middleware=[],
        docs_url=None,
        openapi_url=None,
    )
    async with app.router.lifespan_context(app):
        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(app=app), base_url="http://test"
        ) as client:
            body = {
                "owner_id": 8765,
                "request_key": f"api:test:{uuid4()}",
                "url": "https://example.com/file.zip",
            }
            assert (
                await client.post("/internal/jobs", json=body)
            ).status_code == 401
            health = await client.get("/health")
            assert health.status_code == 200
            service_key = settings.downloader.service_key.get_secret_value()
            headers = {"X-Service-Key": service_key}
            first = await client.post(
                "/internal/jobs", json=body, headers=headers
            )
            second = await client.post(
                "/internal/jobs", json=body, headers=headers
            )
            assert first.status_code == second.status_code == 200
            assert first.json()["id"] == second.json()["id"]
            quota = await client.get("/internal/usage/8765", headers=headers)
            assert quota.json()["reserved"] == 50_000_000
            id = first.json()["id"]
            denied = await client.post(
                f"/internal/jobs/456/{id}/cancel", headers=headers
            )
            assert denied.status_code == 409
            cancelled = await client.post(
                f"/internal/jobs/8765/{id}/cancel", headers=headers
            )
            assert cancelled.status_code == 200
            playlist_body = {
                "request_key": f"api:playlist:{uuid4()}",
                "title": "Music",
            }
            assert (
                await client.post(
                    "/internal/playlists/8765", json=playlist_body
                )
            ).status_code == 401
            playlist = (
                await client.post(
                    "/internal/playlists/8765",
                    json=playlist_body,
                    headers=headers,
                )
            ).json()
            id = playlist["id"]
            assert (
                await client.get(
                    f"/internal/playlists/456/{id}", headers=headers
                )
            ).status_code == 404
            added = await client.post(
                f"/internal/playlists/8765/{id}/add",
                json={
                    "revision": playlist["revision"],
                    "urls": ["https://example.com/song.mp3"],
                },
                headers=headers,
            )
            assert added.status_code == 200 and len(added.json()["urls"]) == 1
            stale = await client.post(
                f"/internal/playlists/8765/{id}/rename",
                json={"revision": playlist["revision"], "title": "Stale"},
                headers=headers,
            )
            assert (
                stale.status_code == 409
                and stale.json()["error"]["message"] == "playlist_changed"
            )
            accepted = await client.post(
                f"/internal/playlists/8765/{id}/download",
                json={
                    "revision": added.json()["revision"],
                    "request_key": f"api:playlist:download:{uuid4()}",
                },
                headers=headers,
            )
            assert (
                accepted.status_code == 200
                and accepted.json()["status"] == "queued"
            )
            await client.post(
                f"/internal/jobs/8765/{accepted.json()['id']}/cancel",
                headers=headers,
            )
            assert (
                await client.get("/internal/usage/8765", headers=headers)
            ).json()["reserved"] == 0
