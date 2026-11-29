from collections.abc import Awaitable, Callable
from gzip import compress

import pytest
from fastapi import FastAPI
from httpx import AsyncClient

from ...conftest import BotPeer, prepare_bot

pytestmark = pytest.mark.integration


async def test_preview_serves_original_motion_with_scoped_thumbnail_fallback(
    app: FastAPI,
    client: AsyncClient,
    bot_peer: BotPeer,
    authorize_admin: Callable[
        [FastAPI, AsyncClient, str, bool], Awaitable[dict[str, str]]
    ],
) -> None:
    bot_id = await prepare_bot(app, "123456705:preview-only")
    headers = await authorize_admin(app, client, "09120000924", True)
    root = f"/admin/telegram/bots/{bot_id}/emoji/sets"
    for format, data, mime in (
        ("tgs", compress(b'{"tgs": 1}'), "application/x-tgsticker"),
        ("webm", b"\x1a\x45\xdf\xa3fixture", "video/webm"),
    ):
        name = "preview_" + format
        bot_peer.sticker_media[name] = (format, data)
        pack = await client.get(f"{root}/{name}", headers=headers)
        assert pack.status_code == 200
        (item,) = pack.json()["data"]["items"]
        assert item["format"] == format
        url = f"{root}/{name}/previews/visible-item"
        assert (
            await client.get(url, params={"motion": "true"})
        ).status_code == 401
        original = await client.get(
            url, headers=headers, params={"motion": "true"}
        )
        assert original.status_code == 200, original.text
        assert original.headers["content-type"] == mime
        assert original.headers["cache-control"] == "no-store"
        assert original.content == data

        ordinary = await client.get(url, headers=headers)
        assert ordinary.headers["content-type"] == "image/png"
        assert (
            await client.get(
                f"{root}/{name}/previews/not-a-member", headers=headers
            )
        ).status_code == 404

        bot_peer.sticker_media[name] = (format, b"invalid bytes")
        fallback = await client.get(
            url, headers=headers, params={"motion": "true"}
        )
        assert fallback.status_code == 200
        assert fallback.headers["content-type"] == "image/png"

    data = compress(b'{"tgs": 2}')
    bot_peer.sticker_media["preview_tgs"] = ("tgs", data)
    custom = f"/admin/telegram/bots/{bot_id}/emoji/custom"
    assert (await client.get(f"{custom}/7788/preview")).status_code == 401
    saved = await client.get(f"{custom}/7788/preview", headers=headers)
    assert saved.status_code == 200, saved.text
    assert saved.headers["content-type"] == "application/x-tgsticker"
    assert saved.content == data
    assert (
        await client.get(f"{custom}/7789/preview", headers=headers)
    ).status_code == 404
