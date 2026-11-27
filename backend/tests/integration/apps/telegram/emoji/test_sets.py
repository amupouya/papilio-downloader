from collections.abc import Awaitable, Callable

import pytest
from fastapi import FastAPI
from httpx import AsyncClient

from ..conftest import BotPeer, complete_registration

pytestmark = pytest.mark.integration


async def test_operator_can_browse_preview_and_create_emoji_sets(
    app: FastAPI,
    client: AsyncClient,
    bot_peer: BotPeer,
    authorize_admin: Callable[
        [FastAPI, AsyncClient, str, bool], Awaitable[dict[str, str]]
    ],
) -> None:
    headers = await authorize_admin(app, client, "09120000856", True)
    standard = await client.get(
        "/admin/telegram/emoji/standard", headers=headers
    )
    assert "✅" in standard.json()["data"]["choices"]
    registered = await client.post(
        "/admin/telegram/bots",
        headers=headers,
        json={"token": "123456706:pack-test-token", "owner_telegram_id": 4789},
    )
    assert registered.status_code == 202, registered.text
    bot_id = await complete_registration(app, registered.json()["data"]["id"])
    root = f"/admin/telegram/bots/{bot_id}/emoji/sets"
    for kind in ("regular", "custom_emoji"):
        name = f"{kind}_by_bot_123456706"
        created = await client.post(
            root,
            headers=headers,
            data={
                "name": name,
                "title": "Test pack",
                "fallback": "✅",
                "kind": kind,
            },
            files={
                "file": ("asset.png", b"\x89PNG\r\n\x1a\nimage", "image/png")
            },
        )
        assert created.status_code == 201, created.text
        assert created.json()["data"]["name"] == name
        assert bot_peer.packs[name] == kind
        listed = await client.get(f"{root}/{name}", headers=headers)
        assert listed.status_code == 200
        assert listed.json()["data"]["kind"] == kind
        (item,) = listed.json()["data"]["items"]
        assert item["emoji"] == "✅" and item["preview_available"]
        assert "private-sticker-file" not in listed.text
        wrong = await client.get(
            f"{root}/{name}/previews/other", headers=headers
        )
        assert wrong.status_code == 404
        preview = await client.get(
            f"{root}/{name}/previews/{item['id']}", headers=headers
        )
        assert preview.status_code == 200, preview.text
        assert preview.headers["content-type"] == "image/png"
        assert preview.content.endswith(b"preview")

        added = await client.post(
            f"{root}/{name}/items",
            headers=headers,
            data={"fallback": "✅"},
            files={
                "file": ("asset.png", b"\x89PNG\r\n\x1a\nsecond", "image/png")
            },
        )
        assert added.status_code == 204, added.text
        assert bot_peer.calls[-1] == (123456706, "addStickerToSet")

    bot_peer.unavailable.add("preview")
    unavailable = await client.get(
        f"{root}/{name}/previews/visible-item", headers=headers
    )
    assert unavailable.status_code == 502
    assert "pack-test-token" not in unavailable.text
