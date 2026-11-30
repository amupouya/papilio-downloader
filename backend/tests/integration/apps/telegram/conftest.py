import json
from collections.abc import AsyncGenerator, Awaitable, Callable
from dataclasses import dataclass, field

import pytest
from aiogram.client.session.aiohttp import AiohttpSession
from aiogram.client.session.base import BaseSession
from aiogram.client.telegram import TelegramAPIServer
from aiohttp import web
from dishka import Provider, Scope, provide
from fastapi import FastAPI
from httpx import AsyncClient

from src.apps.core.access.roles.app.interfaces.services import IRoleService
from src.apps.core.access.roles.domain.dtos.records import RoleCreate
from src.apps.core.access.users.app.interfaces.writes import IUserCreateService
from src.apps.core.access.users.domain.dtos.records import UserCreate
from src.apps.telegram.connections.bots.app.interfaces.registration import (
    IBotRegistrationPipeline,
    IBotRegistrationService,
)
from src.apps.telegram.connections.bots.app.services.registrations import (
    BotRegistrations,
)
from src.apps.telegram.connections.bots.domain.dtos.records import (
    TelegramBotWrite,
)
from src.bootstrap.api import create_api_app
from src.settings.config import DownloaderSettings


@pytest.fixture
def authorize_admin() -> Callable[
    [FastAPI, AsyncClient, str, bool], Awaitable[dict[str, str]]
]:
    async def authorize(
        app: FastAPI, client: AsyncClient, mobile: str, super_admin: bool
    ) -> dict[str, str]:
        password = "isolated-telegram-operator"
        async with app.state.dishka_container() as scope:
            roles = await scope.get(IRoleService)
            role = await roles.create(
                RoleCreate(key=f"telegram-{mobile}", title="Telegram operator")
            )
            users = await scope.get(IUserCreateService)
            await users.create(
                UserCreate(
                    role_id=role.id,
                    first_name="Telegram",
                    last_name="Operator",
                    mobile=mobile,
                    password=password,
                ),
                super_admin=super_admin,
            )
        result = await client.post(
            "/admin/auth/tokens", json={"mobile": mobile, "password": password}
        )
        assert result.status_code == 200, result.text
        return {
            "Authorization": f"Bearer {result.json()['data']['access_token']}"
        }

    return authorize


async def complete_registration(app: FastAPI, id: int) -> int:
    pipeline = await app.state.dishka_container.get(IBotRegistrationPipeline)
    await pipeline.verify(id)
    async with app.state.dishka_container() as scope:
        registrations = await scope.get(BotRegistrations)
        attempt = await registrations.get(id)
    assert attempt.bot_id is not None, attempt.error_code
    return attempt.bot_id


async def prepare_bot(app: FastAPI, token: str) -> int:
    async with app.state.dishka_container() as scope:
        command = await scope.get(IBotRegistrationService)
        attempt = await command.register(
            TelegramBotWrite.model_validate({"token": token})
        )
    return await complete_registration(app, attempt.id)


@dataclass
class BotPeer:
    origin: str = ""
    sticker_media: dict[str, tuple[str, bytes]] = field(default_factory=dict)
    premium: dict[int, bool] = field(default_factory=dict)
    hooks: dict[int, dict[str, str]] = field(default_factory=dict)
    packs: dict[str, str] = field(default_factory=dict)
    calls: list[tuple[int, str]] = field(default_factory=list)
    unavailable: set[str] = field(default_factory=set)
    rejected: set[str] = field(default_factory=set)
    channels: dict[str, int] = field(default_factory=dict)
    channel_status: dict[tuple[int, int], str] = field(default_factory=dict)
    membership_reads: list[tuple[int, int]] = field(default_factory=list)
    replies: list[tuple[str, str, str]] = field(default_factory=list)
    photos: list[bytes] = field(default_factory=list)

    async def request(self, request: web.Request) -> web.Response:
        token = request.match_info["token"]
        id = int(token.partition(":")[0])
        method = request.match_info["method"]
        self.calls.append((id, method))
        if method in self.unavailable:
            return web.json_response(
                {"ok": False, "error_code": 500, "description": token},
                status=500,
            )
        if method in self.rejected or token.endswith("invalid"):
            return web.json_response(
                {"ok": False, "error_code": 401, "description": token},
                status=401,
            )
        data = await request.post()
        if method == "getMe":
            result = {
                "id": id,
                "is_bot": True,
                "first_name": f"Bot {id}",
                "username": f"bot_{id}",
            }
        elif method == "getChat":
            username = str(data["chat_id"]).removeprefix("@")
            result = {
                "id": self.channels[username],
                "type": "channel",
                "title": f"Channel {username}",
                "username": username,
                "accent_color_id": 0,
                "max_reaction_count": 1,
                "accepted_gift_types": {
                    "unlimited_gifts": False,
                    "limited_gifts": False,
                    "unique_gifts": False,
                    "premium_subscription": False,
                    "gifts_from_channels": False,
                },
            }
        elif method == "getChatMember":
            channel = int(str(data["chat_id"]))
            member = int(str(data["user_id"]))
            user = {
                "id": member,
                "is_bot": False,
                "first_name": "Owner",
            }
            if self.premium.get(id, False):
                user["is_premium"] = True
            if channel in self.channels.values():
                self.membership_reads.append((channel, member))
            status = self.channel_status.get((channel, member), "member")
            result = {"status": status, "user": user}
            if status == "creator":
                result["is_anonymous"] = False
        elif method in ("sendMessage", "sendPhoto", "sendRichMessage"):
            photo = str(data.get("photo", ""))
            if photo.startswith("attach://"):
                part = data[photo.removeprefix("attach://")]
                assert isinstance(part, web.FileField)
                self.photos.append(part.file.read())
            text = str(data.get("text", data.get("photo", "")))
            if method == "sendRichMessage":
                text = json.loads(str(data["rich_message"]))["html"]
            self.replies.append(
                (method, text, str(data.get("reply_markup", "")))
            )
            result = {
                "message_id": len(self.replies),
                "date": 1900000000,
                "chat": {"id": int(str(data["chat_id"])), "type": "private"},
            }
        elif method == "answerCallbackQuery":
            result = True
        elif method == "setWebhook":
            self.hooks[id] = {key: str(value) for key, value in data.items()}
            result = True
        elif method == "getWebhookInfo":
            hook = self.hooks.get(id, {})
            result = {
                "url": hook.get("url", ""),
                "has_custom_certificate": False,
                "pending_update_count": 8,
                "allowed_updates": json.loads(
                    hook.get("allowed_updates", "[]")
                ),
                "last_error_message": token,
            }
        elif method == "deleteWebhook":
            assert data["drop_pending_updates"] == "false"
            self.hooks.pop(id, None)
            result = True
        elif method == "getStickerSet":
            name = str(data["name"])
            kind = self.packs.get(name, "custom_emoji")
            format, _ = self.sticker_media.get(name, ("static", b""))
            result = {
                "name": name,
                "title": "Test pack",
                "sticker_type": kind,
                "stickers": [
                    {
                        "file_id": "private-sticker-" + name
                        if format != "static"
                        else "private-sticker-file",
                        "file_unique_id": "visible-item",
                        "type": kind,
                        "width": 100,
                        "height": 100,
                        "is_animated": format == "tgs",
                        "is_video": format == "webm",
                        "emoji": "✅",
                        "custom_emoji_id": "7788",
                        "thumbnail": {
                            "file_id": "thumb-id",
                            "file_unique_id": "thumb-key",
                            "width": 100,
                            "height": 100,
                        },
                    }
                ],
            }
        elif method == "getCustomEmojiStickers":
            (custom_id,) = json.loads(str(data["custom_emoji_ids"]))
            result = (
                [
                    {
                        "file_id": "private-sticker-preview_tgs",
                        "file_unique_id": "visible-item",
                        "type": "custom_emoji",
                        "width": 100,
                        "height": 100,
                        "is_animated": True,
                        "is_video": False,
                        "custom_emoji_id": custom_id,
                    }
                ]
                if custom_id == "7788"
                else []
            )
        elif method == "getFile":
            file_id = str(data["file_id"])
            if file_id == "thumb-id":
                path = "preview.png"
            else:
                assert file_id.startswith("private-sticker-")
                path = file_id.removeprefix("private-sticker-")
                assert path in self.sticker_media
            result = {
                "file_id": file_id,
                "file_unique_id": "thumb-key",
                "file_path": path,
            }
        elif method == "addStickerToSet":
            sticker = json.loads(str(data["sticker"]))
            assert sticker["sticker"].removeprefix("attach://") in data
            assert data["user_id"] == "4789"
            assert str(data["name"]) in self.packs
            result = True
        else:
            assert method == "createNewStickerSet"
            (sticker,) = json.loads(str(data["stickers"]))
            part = sticker["sticker"].removeprefix("attach://")
            assert part in data
            assert sticker["emoji_list"] == ["✅"]
            assert sticker["format"] == "static"
            assert data["user_id"] == "4789"
            self.packs[str(data["name"])] = str(data["sticker_type"])
            result = True
        return web.json_response({"ok": True, "result": result})

    def provider(self) -> Provider:
        origin = self.origin

        class PeerProvider(Provider):
            @provide(scope=Scope.APP, override=True)
            async def session(self) -> AsyncGenerator[BaseSession]:
                async with AiohttpSession(
                    api=TelegramAPIServer.from_base(origin), timeout=3
                ) as session:
                    yield session

        return PeerProvider()


@pytest.fixture
async def bot_peer() -> AsyncGenerator[BotPeer]:
    peer = BotPeer()
    telegram = web.Application()
    telegram.router.add_post("/bot{token}/{method}", peer.request)

    async def image(request: web.Request) -> web.Response:
        path = request.match_info["file"]
        if path in peer.sticker_media:
            _, data = peer.sticker_media[path]
            return web.Response(body=data)
        assert path == "preview.png"
        if "preview" in peer.unavailable:
            return web.Response(status=502)
        return web.Response(
            body=b"\x89PNG\r\n\x1a\npreview", content_type="image/png"
        )

    telegram.router.add_get("/file/bot{token}/{file}", image)
    runner = web.AppRunner(telegram)
    await runner.setup()
    try:
        site = web.TCPSite(runner, "127.0.0.1", 0)
        await site.start()
        peer.origin = f"http://127.0.0.1:{runner.addresses[0][1]}"
        yield peer
    finally:
        await runner.cleanup()


@pytest.fixture
def app(pg: DownloaderSettings, bot_peer: BotPeer) -> FastAPI:
    return create_api_app(pg, providers=(bot_peer.provider(),))
