"""Revocable sharing uses production HTTP/DI and isolated MySQL."""

import pytest

pytestmark = pytest.mark.integration
async def test_shared_playlist_separates_view_and_add_permissions(client):
    created = await client.post(
        "/internal/playlists/123",
        json={"request_key": "shared-first", "title": "Shared songs"},
    )
    assert created.status_code == 200
    playlist = created.json()
    id = playlist["id"]
    route = f"/internal/playlist-shares/123/{id}"
    shared = await client.post(route, json={"allow_add": False})
    assert shared.status_code == 200
    token = shared.json()["token"]
    viewed = await client.get(f"/internal/shared-playlists/456/{token}")
    assert viewed.status_code == 200
    assert viewed.json()["playlist"]["id"] == id
    assert viewed.json()["can_add"] is False
    forbidden = await client.post(
        f"/internal/shared-playlists/456/{token}/add",
        json={"revision": 1, "urls": ["https://example.org/song.mp3"]},
    )
    assert forbidden.status_code == 409
    assert forbidden.json()["error"]["message"] == "playlist_add_forbidden"
    stranger = await client.post(
        f"/internal/playlist-shares/456/{id}", json={"allow_add": True}
    )
    assert stranger.status_code == 404
    changed = await client.post(route, json={"allow_add": True})
    assert changed.status_code == 200
    assert changed.json()["token"] == token
    added = await client.post(
        f"/internal/shared-playlists/456/{token}/add",
        json={"revision": 1, "urls": ["https://example.org/song.mp3"]},
    )
    assert added.status_code == 200
    assert added.json()["playlist"]["urls"] == ["https://example.org/song.mp3"]
    stale = await client.post(
        f"/internal/shared-playlists/789/{token}/add",
        json={"revision": 1, "urls": ["https://example.org/other.mp3"]},
    )
    assert stale.status_code == 409
    assert stale.json()["error"]["message"] == "playlist_changed"
    revoked = await client.post(route + "/revoke")
    assert revoked.status_code == 200
    expired = await client.get(f"/internal/shared-playlists/456/{token}")
    assert expired.status_code == 404
    renewed = await client.post(route, json={"allow_add": False})
    assert renewed.status_code == 200
    assert renewed.json()["token"] != token
    still_expired = await client.get(f"/internal/shared-playlists/456/{token}")
    assert still_expired.status_code == 404


async def test_shared_download_is_owned_and_reserved_by_recipient(client):
    created = await client.post(
        "/internal/playlists/123",
        json={"request_key": "recipient-test", "title": "Music"},
    )
    id = created.json()["id"]
    added = await client.post(
        f"/internal/playlists/123/{id}/add",
        json={"revision": 1, "urls": ["https://example.org/music.mp3"]},
    )
    assert added.status_code == 200
    shared = await client.post(
        f"/internal/playlist-shares/123/{id}", json={"allow_add": False}
    )
    token = shared.json()["token"]
    body = {"revision": 2, "request_key": "recipient-download"}
    download = await client.post(
        f"/internal/shared-playlists/456/{token}/download", json=body
    )
    assert download.status_code == 200
    job = download.json()
    recipient = await client.get(f"/internal/jobs/456/{job['id']}")
    assert recipient.status_code == 200
    owner = await client.get(f"/internal/jobs/123/{job['id']}")
    assert owner.status_code == 404
    repeated = await client.post(
        f"/internal/shared-playlists/456/{token}/download", json=body
    )
    assert repeated.status_code == 200
    assert repeated.json()["id"] == job["id"]
    await client.post(f"/internal/playlist-shares/123/{id}/revoke")
    rejected = await client.post(
        f"/internal/shared-playlists/456/{token}/download",
        json={"revision": 2, "request_key": "after-revocation"},
    )
    assert rejected.status_code == 404
