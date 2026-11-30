from asyncio import Event, create_task, gather, sleep, timeout, wait_for
from collections.abc import AsyncGenerator
from contextlib import AsyncExitStack
from datetime import UTC, datetime, timedelta
from json import loads
from os import environ
from pathlib import Path

import pytest
from aiogram.client.session.aiohttp import AiohttpSession
from aiogram.client.session.base import BaseSession
from aiogram.client.telegram import TelegramAPIServer
from aiohttp import web
from anyio.streams.file import FileReadStream
from dishka import Provider, Scope, provide
from httpx import ASGITransport, AsyncClient
from papilio.infra.db.connection import DBConnection
from papilio.infra.db.uow import PGUnitOfWork
from sqlalchemy import select
from taskiq.receiver import Receiver

from scripts.seed.registry import registered_seeds
from scripts.seed.run import run_seeds
from src.apps.core.access.roles.app.interfaces.services import IRoleService
from src.apps.core.access.roles.domain.dtos.crud import RoleCreate
from src.apps.core.access.users.app.interfaces.writes import IUserCreateService
from src.apps.core.access.users.domain.dtos.crud import UserCreate
from src.apps.core.downloader.download.app.interfaces.downloads import (
    IDownload,
)
from src.apps.core.downloader.download.app.interfaces.preparation import (
    IDownloadPreparation,
)
from src.apps.core.downloader.download.domain.models.files import (
    DownloadStored,
)
from src.apps.core.downloader.download.domain.models.selections import (
    SelectedAsset,
)
from src.apps.core.downloader.links.domain.models.events import LinkTarget
from src.apps.core.downloader.process.app.interfaces.progress import (
    IProcessSamples,
)
from src.apps.core.downloader.process.domain.models.samples import (
    TransferProgress,
)
from src.apps.core.media.formats.domain.enums.format import OutputFormat
from src.apps.core.storage.configs.app.interfaces.services import (
    IStorageConfigService,
)
from src.apps.core.storage.configs.domain.dtos.storage import (
    StorageConfigWrite,
)
from src.apps.core.storage.configs.domain.enums.backends import StorageBackend
from src.apps.core.storage.files.app.interfaces.uploads import IFileUpload
from src.apps.core.storage.files.domain.dtos.uploads import FileUpload
from src.apps.telegram.appearance.buttons.domain.enums.keys import ButtonKey
from src.apps.telegram.appearance.content.app.interfaces.records import (
    ITelegramContent,
)
from src.apps.telegram.appearance.content.domain.dtos.write import (
    TelegramContentWrite,
)
from src.apps.telegram.connections.webhooks.app.interfaces.changes import (
    IWebhookChangePipeline,
)
from src.apps.telegram_ui.deliveries.infra.broker.config import BrokerConfig
from src.apps.telegram_ui.deliveries.infra.broker.tasks import deliver_files
from src.apps.telegram_ui.interaction.app.interfaces.views import (
    ITelegramSearch,
)
from src.apps.telegram_ui.interaction.domain.enums.search import SearchSource
from src.apps.telegram_ui.interaction.domain.models.search import SearchResult
from src.apps.telegram_ui.interaction.tg.bindings import (
    DefaultFormatPick,
    DownloadFormatInspect,
    DownloadFormatPick,
)
from src.apps.telegram_ui.interaction.tg.presentation import SearchCard
from src.bootstrap.api import create_api_app
from src.bootstrap.events import create_events_app
from src.bootstrap.outbox import pending
from src.bootstrap.relay import create_relay_app
from src.bootstrap.scheduler import create_scheduler
from src.settings.config import DownloaderSettings, NatsConfig
from src.shared.enums.media import MediaKind
from src.shared.media.results import MediaAsset
from src.shared.messenger.webhooks import WebhookSecret

from ..telegram.conftest import prepare_bot

pytestmark = pytest.mark.integration


async def test_webhook_search_and_links_deliver_originals_once(
    pg: DownloaderSettings, tmp_path: Path
) -> None:
    server = environ.get("PAPILIO_TEST_NATS_URL")
    if not server:
        pytest.skip("Requires isolated NATS JetStream")
    pg.nats = NatsConfig(servers=[server])
    pg.storage.path = str(tmp_path / "storage")
    pg.storage.temp_dir = str(tmp_path / "temporary")
    assert pg.db is not None
    await run_seeds(pg.db, registered_seeds())
    token = "123454321:isolated-bot-secret"
    source_url = "https://youtu.be/abcdefghijk"
    partial_url = "https://youtu.be/bcdefghijkl"
    payload = b"the original file from the controlled source"
    source_path = tmp_path / "original"
    source_path.write_bytes(payload)
    actor = {"id": 671123894, "is_bot": False, "first_name": "Reader"}
    bot_user = {
        "id": 123454321,
        "is_bot": True,
        "first_name": "Test bot",
        "username": "test_downloader_bot",
    }
    chat = {"id": actor["id"], "type": "private"}
    group = {
        "id": -1001234111101,
        "type": "supergroup",
        "title": "Group",
        "is_forum": True,
    }
    channel = {"id": -1001234111102, "type": "channel", "title": "Channel"}
    sent: list[tuple[str, str]] = []
    edits: list[tuple[int, str]] = []
    uploads: list[bytes] = []
    photos: list[str] = []
    sent_documents: list[dict[str, object]] = []
    shared_documents: list[tuple[int, str | None, int]] = []
    deleted_documents: list[int] = []
    downloaded: list[str] = []
    selected_formats: list[OutputFormat] = []
    refused: list[bytes] = []
    unavailable = False
    transfer_permitted = Event()
    download_complete = False

    class Source:
        def __init__(self, files: IFileUpload) -> None:
            self.files = files

        async def store(
            self,
            target: LinkTarget,
            *,
            download_id: int | None = None,
            output_format: OutputFormat = OutputFormat.ORIGINAL,
        ) -> AsyncGenerator[DownloadStored]:
            downloaded.append(target.url)
            selected_formats.append(output_format)
            await transfer_permitted.wait()
            names = (
                ("original.bin", "refused.bin")
                if target.identity == "bcdefghijkl"
                else ("original.bin",)
            )
            for position, filename in enumerate(names, 1):
                async with await FileReadStream.from_path(
                    source_path
                ) as stream:
                    saved = await self.files.upload(
                        stream,
                        FileUpload(
                            original_name=filename,
                            mime_type="application/octet-stream",
                        ),
                        max_bytes=1024,
                    )
                yield DownloadStored(
                    position=position,
                    file_id=saved.file.id,
                    size_bytes=len(payload),
                )

    class FormatSource:
        async def prepare(
            self,
            target: LinkTarget,
            *,
            output_format: OutputFormat = OutputFormat.ORIGINAL,
        ) -> AsyncGenerator[SelectedAsset]:
            assert sent[-1][0] == "answerCallbackQuery"
            assert target.url == source_url
            yield SelectedAsset(
                MediaAsset(
                    "https://cdn.example/video",
                    MediaKind.VIDEO,
                    "mp4",
                    native_resolutions=(720,),
                    has_audio=True,
                )
            )

    class Samples:
        async def find(self, download_id: int) -> TransferProgress:
            return TransferProgress(
                1,
                100_000_000,
                100_000_000 if download_complete else 42_000_000,
                14_000_000,
                14_000_000,
                7_000_000,
                datetime.now(UTC),
            )

        async def save(
            self, download_id: int, sample: TransferProgress, *, ttl: object
        ) -> None:
            pass

        async def delete(self, download_id: int) -> None:
            pass

    hits = {
        SearchSource.SOUNDCLOUD: SearchResult(
            "Great <track>",
            source_url,
            "Creator",
            75,
            thumbnail_url="https://i1.sndcdn.com/track.jpg",
        ),
        SearchSource.YOUTUBE: SearchResult(
            "Great <video>",
            source_url,
            duration_seconds=150,
            thumbnail_url="https://i.ytimg.com/vi/abcdefghijk/hqdefault.jpg",
            creator="Example Channel",
        ),
        SearchSource.PINTEREST: SearchResult(
            "Great <pin>",
            "https://www.pinterest.com/pin/42/",
            thumbnail_url="https://i.pinimg.com/474x/example.jpg",
            creator="Example Pinner",
        ),
    }

    class Search:
        async def find(
            self,
            source: SearchSource,
            text: str,
        ) -> tuple[SearchResult, ...]:
            assert text == "test track"
            return (hits[source],)

    async def telegram(request: web.Request) -> web.Response:
        assert request.match_info["token"] == token
        action = request.match_info["action"]
        response = {
            "date": 2000000000,
            "chat": chat,
            "message_id": len(sent) + 101,
            "from": bot_user,
        }
        if action == "getMe":
            return web.json_response(
                {
                    "ok": True,
                    "result": {**bot_user, "supports_inline_queries": True},
                }
            )
        form = await request.post()
        if action == "sendRichMessage":
            rich = loads(str(form["rich_message"]))["html"]
            assert "<table bordered striped compact>" in rich
            assert "<thead>" not in rich and "<tbody>" not in rich
            if "来源" in rich:
                assert "<th>平台</th>" in rich
            elif "Источники" in rich:
                assert "<th>Источник</th>" in rich
            else:
                assert '<tg-emoji emoji-id="5368324170671202286">' in rich
            sent.append(("rich", rich))
            return web.json_response(
                {"ok": False, "error_code": 404, "description": "Not found"},
                status=404,
            )
        if action == "answerCallbackQuery":
            sent.append((action, str(form.get("text", ""))))
            return web.json_response({"ok": True, "result": True})
        if action in ("setWebhook", "answerInlineQuery"):
            sent.append(
                (action, str(form.get("results", form.get("url", ""))))
            )
            if action == "setWebhook":
                assert form["secret_token"] == WebhookSecret.derive(token)
                assert set(loads(str(form["allowed_updates"]))) == {
                    "callback_query",
                    "chat_member",
                    "my_chat_member",
                    "channel_post",
                    "inline_query",
                    "message",
                }
            return web.json_response({"ok": True, "result": True})
        if unavailable and action == "sendMessage":
            return web.json_response(
                {"ok": False, "error_code": 500, "description": token},
                status=500,
            )
        destination = int(str(form["chat_id"]))
        assert destination in (chat["id"], group["id"], channel["id"])
        response["chat"] = next(
            item
            for item in (chat, group, channel)
            if item["id"] == destination
        )
        if action == "deleteMessage":
            deleted_documents.append(int(str(form["message_id"])))
            return web.json_response({"ok": True, "result": True})
        if action == "sendDocument":
            attachment = str(form["document"]).removeprefix("attach://")
            document = form[attachment]
            assert isinstance(document, web.FileField)
            if document.filename == "refused.bin":
                refused.append(document.file.read())
                return web.json_response(
                    {
                        "ok": False,
                        "error_code": 400,
                        "description": "File refused",
                    },
                    status=400,
                )
            assert document.filename == "original.bin"
            uploads.append(document.file.read())
            response["message_id"] = 500 + len(uploads)
            response["date"] = int(datetime.now(UTC).timestamp())
            if "caption" in form:
                response["caption"] = str(form["caption"])
            response["document"] = {
                "file_id": "confirmed-file",
                "file_unique_id": "unique",
            }
            if destination == actor["id"]:
                response["reply_markup"] = loads(str(form["reply_markup"]))
            else:
                assert "reply_markup" not in form
                reply = loads(str(form["reply_parameters"]))["message_id"]
                thread = (
                    str(form["message_thread_id"])
                    if "message_thread_id" in form
                    else None
                )
                shared_documents.append((destination, thread, reply))
            sent_documents.append(response)
        elif action in {"sendMessage", "editMessageText"}:
            sent.append((str(form["text"]), str(form.get("reply_markup", ""))))
            if action == "editMessageText":
                edits.append((int(str(form["message_id"])), str(form["text"])))
        else:
            assert action == "sendPhoto"
            assert form["photo"] == "https://image.example.test/cover.jpg"
            photos.append(str(form["photo"]))
            response["photo"] = [
                {
                    "file_id": "cover",
                    "file_unique_id": "cover-id",
                    "width": 320,
                    "height": 180,
                }
            ]
        return web.json_response({"ok": True, "result": response})

    peer = web.Application()
    peer.router.add_post("/bot{token}/{action}", telegram)
    runner = web.AppRunner(peer)
    await runner.setup()
    async with AsyncExitStack() as stack:
        stack.push_async_callback(runner.cleanup)
        await web.TCPSite(runner, "127.0.0.1", 0).start()
        origin = f"http://127.0.0.1:{runner.addresses[0][1]}"

        class Fixtures(Provider):
            download = provide(
                Source, provides=IDownload, scope=Scope.APP, override=True
            )
            format_source = provide(
                FormatSource,
                provides=IDownloadPreparation,
                scope=Scope.APP,
                override=True,
            )
            search = provide(
                Search,
                provides=ITelegramSearch,
                scope=Scope.APP,
                override=True,
            )
            samples = provide(
                Samples,
                provides=IProcessSamples,
                scope=Scope.APP,
                override=True,
            )

            @provide(scope=Scope.APP, override=True)
            async def session(self) -> AsyncGenerator[BaseSession]:
                async with AiohttpSession(
                    api=TelegramAPIServer.from_base(origin), timeout=3
                ) as session:
                    yield session

        app = create_api_app(pg, providers=(Fixtures(),))
        await stack.enter_async_context(app.router.lifespan_context(app))
        client = await stack.enter_async_context(
            AsyncClient(
                transport=ASGITransport(app=app), base_url="http://test"
            )
        )
        bot_id = await prepare_bot(app, token)
        async with app.state.dishka_container() as scope:
            roles = await scope.get(IRoleService)
            role = await roles.create(
                RoleCreate(key="telegram-ui-test", title="UI test")
            )
            operators = await scope.get(IUserCreateService)
            await operators.create(
                UserCreate(
                    role_id=role.id,
                    first_name="UI",
                    last_name="Operator",
                    mobile="09120000857",
                    password="test-only-ui-password",
                ),
                super_admin=True,
            )
            content = await scope.get(ITelegramContent)
            await content.save(
                bot_id,
                TelegramContentWrite.model_validate(
                    {
                        "texts": {
                            "welcome": "سلام از تست",
                            "button_search_pinterest": "پین‌ها",
                            "search_menu": "منبع رسانه را انتخاب کن.",
                            "transfer_complete": "{count} فایل دریافت شد.",
                        },
                        "images": {
                            "welcome": "https://image.example.test/cover.jpg",
                            "search": "https://image.example.test/cover.jpg",
                            "complete": "https://image.example.test/cover.jpg",
                        },
                    }
                ),
            )
            storage = await scope.get(IStorageConfigService)
            await storage.save(
                StorageConfigWrite(backend=StorageBackend.LOCAL)
            )

        path = f"/telegram/bots/{bot_id}/updates"
        headers = {
            "X-Telegram-Bot-Api-Secret-Token": WebhookSecret.derive(token)
        }

        def message(text: str, **extra: object) -> dict[str, object]:
            return {
                "message_id": 10,
                "date": 2000000000,
                "chat": chat,
                "from": actor,
                "text": text,
                **extra,
            }

        async def post(update: dict[str, object]) -> None:
            result = await client.post(path, headers=headers, json=update)
            assert result.status_code == 204, result.text

        def format_callback(
            update: int,
            request_id: int,
            url: str,
            output: OutputFormat | DownloadFormatInspect | None,
        ) -> dict[str, object]:
            formatted = (
                output.pack()
                if isinstance(output, DownloadFormatInspect)
                else DownloadFormatPick(
                    request_id=request_id, output_format=output
                ).pack()
            )
            buttons = loads(sent[-1][1])["inline_keyboard"]
            assert any(
                item["callback_data"] == formatted
                for row in buttons
                for item in row
            )
            return {
                "update_id": update,
                "callback_query": {
                    "id": f"format-{update}",
                    "chat_instance": "private",
                    "from": actor,
                    "data": formatted,
                    "message": message(
                        "Media link",
                        **{"from": bot_user},
                        reply_markup={"inline_keyboard": buttons},
                        entities=[
                            {
                                "offset": 0,
                                "length": 10,
                                "type": "text_link",
                                "url": url,
                            }
                        ],
                    ),
                },
            }

        managed_path = f"/admin/telegram/bots/{bot_id}/webhook/inbox"
        inbox = {"base_url": "https://bot.example.test"}
        assert (await client.put(managed_path, json=inbox)).status_code == 401
        auth = await client.post(
            "/admin/auth/tokens",
            json={
                "mobile": "09120000857",
                "password": "test-only-ui-password",
            },
        )
        admin_headers = {
            "Authorization": f"Bearer {auth.json()['data']['access_token']}"
        }
        settings = await client.put(
            f"/admin/telegram/bots/{bot_id}/settings",
            headers=admin_headers,
            json={"name": "Test bot", "delete_after_save": True},
        )
        assert settings.status_code == 200
        button_root = f"/admin/telegram/bots/{bot_id}/buttons"
        button_list = await client.get(button_root, headers=admin_headers)
        assert button_list.status_code == 200
        assert {row["key"] for row in button_list.json()["data"]} == (
            set(ButtonKey) - {ButtonKey.SOURCES}
        )
        for key, style, emoji in (
            ("search_youtube", "danger", "🎞"),
            ("search_soundcloud", "success", "🎵"),
            ("search_pinterest", "primary", "📌"),
            ("download_status", "success", "📥"),
        ):
            saved = await client.put(
                f"{button_root}/{key}",
                headers=admin_headers,
                json={
                    "style": style,
                    "emoji": emoji,
                    "custom_emoji_id": "247",
                },
            )
            assert saved.status_code == 200
        registered = await client.put(
            managed_path, headers=admin_headers, json=inbox
        )
        assert registered.status_code == 202, registered.text
        assert not any(item[0] == "setWebhook" for item in sent)
        change_id = registered.json()["data"]["id"]
        pipeline = await app.state.dishka_container.get(IWebhookChangePipeline)
        assert not await pipeline.apply(change_id)
        finished = await client.get(
            f"/admin/telegram/bots/{bot_id}/webhook/changes/{change_id}",
            headers=admin_headers,
        )
        assert finished.json()["data"]["status"] == "applied"
        assert sent[-1] == ("setWebhook", f"https://bot.example.test{path}")

        assert (
            await client.post(path, content=b"malformed")
        ).status_code == 403
        assert (
            await client.post(path, headers=headers, content=b"malformed")
        ).status_code == 422
        await post({"update_id": 10, "message": message("/start")})
        assert "سلام از تست" in sent[-1][0]
        home_keys = loads(sent[-1][1])["inline_keyboard"]
        assert [row[0]["style"] for row in home_keys[:3]] == [
            "danger",
            "success",
            "primary",
        ]
        assert [
            row[0]["switch_inline_query_current_chat"] for row in home_keys[:3]
        ] == ["youtube: ", "soundcloud: ", "pinterest: "]
        assert home_keys[3][0]["callback_data"] == "padsp:overview"
        assert home_keys[3][0]["style"] == "success"
        assert [button["url"] for button in home_keys[-1]] == [
            "https://t.me/test_downloader_bot?startgroup",
            "https://t.me/test_downloader_bot?startchannel&admin=post_messages",
        ]
        await post({"update_id": 102, "message": message("/settings")})
        assert "تنظیمات من" in sent[-1][0]
        assert "720p" in sent[-1][0]
        settings_keys = loads(sent[-1][1])["inline_keyboard"]
        assert [row[0]["callback_data"] for row in settings_keys[:4]] == [
            "padsp:language",
            "padsp:mode",
            "padsp:video_format",
            "padsp:audio_format",
        ]
        await post(
            {
                "update_id": 103,
                "callback_query": {
                    "id": "settings-ru",
                    "chat_instance": "private",
                    "from": actor,
                    "data": "padsc:language:ru",
                    "message": message("Settings", **{"from": bot_user}),
                },
            }
        )
        await post({"update_id": 104, "message": message("/start")})
        assert any(key == "rich" and "Источники" in body for key, body in sent)
        assert "Источники" in sent[-1][0]
        await post(
            {
                "update_id": 105,
                "callback_query": {
                    "id": "settings-auto",
                    "chat_instance": "private",
                    "from": actor,
                    "data": "padsc:language:auto",
                    "message": message("Settings", **{"from": bot_user}),
                },
            }
        )
        await post(
            {
                "update_id": 109,
                "message": message(
                    "/sources", **{"from": {**actor, "language_code": "zh-CN"}}
                ),
            }
        )
        assert "<b>来源</b>" in sent[-1][0]
        assert "<b>YouTube</b>" in sent[-1][0]
        assert "播放列表" in sent[-1][0]
        assert (
            loads(sent[-1][1])["inline_keyboard"][0][0]["callback_data"]
            == "pad:home"
        )
        await post({"update_id": 110, "message": message("/search")})
        assert "منبع رسانه را انتخاب کن." in sent[-1][0]
        assert len(photos) == 3
        keyboard = loads(sent[-1][1])["inline_keyboard"]
        assert [
            row[0]["switch_inline_query_current_chat"] for row in keyboard[:3]
        ] == ["youtube: ", "soundcloud: ", "pinterest: "]
        assert [row[0]["style"] for row in keyboard[:3]] == [
            "danger",
            "success",
            "primary",
        ]
        assert [row[0]["text"] for row in keyboard[:3]] == [
            "🎞 YouTube",
            "🎵 SoundCloud",
            "📌 پین‌ها",
        ]
        assert all("icon_custom_emoji_id" not in row[0] for row in keyboard)

        await post(
            {
                "update_id": 11,
                "message": message(
                    "test track",
                    reply_to_message=message(
                        SearchCard.prompt(SearchSource.SOUNDCLOUD),
                        **{"from": bot_user},
                    ),
                ),
            }
        )
        assert "Great &lt;track&gt;" in sent[-1][0]
        button = loads(sent[-1][1])["inline_keyboard"][0][0]["callback_data"]
        await post(
            {
                "update_id": 12,
                "callback_query": {
                    "id": "pick",
                    "chat_instance": "private",
                    "from": actor,
                    "data": button,
                    "message": message(
                        "Great track",
                        **{"from": bot_user},
                        entities=[
                            {
                                "offset": 0,
                                "length": 11,
                                "type": "text_link",
                                "url": source_url,
                            }
                        ],
                    ),
                },
            }
        )

        assert "کیفیت یا نوع فایل" in sent[-1][0]
        assert downloaded == []
        initial = loads(sent[-1][1])["inline_keyboard"]
        assert not any(
            ":v" in button["callback_data"]
            for row in initial
            for button in row
        )
        await post(
            format_callback(
                125, 12, source_url, DownloadFormatInspect(request_id=12)
            )
        )
        verified = loads(sent[-1][1])["inline_keyboard"]
        qualities = {
            button["callback_data"]
            for row in verified
            for button in row
            if ":v" in button["callback_data"]
        }
        assert qualities == {"padf:12:v720"}
        await post(
            format_callback(122, 12, source_url, OutputFormat.VIDEO_720)
        )
        await post({"update_id": 123, "message": message("/quality")})
        await post(
            {
                "update_id": 124,
                "callback_query": {
                    "id": "format-default",
                    "chat_instance": "private",
                    "from": actor,
                    "data": DefaultFormatPick(
                        output_format=OutputFormat.AUDIO
                    ).pack(),
                    "message": message("Preferences", **{"from": bot_user}),
                },
            }
        )
        assert "پیش‌فرض دانلود ذخیره شد" in sent[-1][1]

        for update_id, source, description in (
            (119, SearchSource.SOUNDCLOUD, "Creator · 1:15 · SoundCloud"),
            (130, SearchSource.YOUTUBE, "Example Channel · 2:30 · YouTube"),
            (131, SearchSource.PINTEREST, "Example Pinner · Pinterest"),
        ):
            await post(
                {
                    "update_id": update_id,
                    "inline_query": {
                        "id": f"inline-{source}",
                        "from": actor,
                        "query": f"{source}: test track",
                        "offset": "",
                    },
                }
            )
            assert sent[-1][0] == "answerInlineQuery"
            (article,) = loads(sent[-1][1])
            hit = hits[source]
            assert article["title"] == hit.title
            assert article["thumbnail_url"] == hit.thumbnail_url
            assert article["description"] == description
            selected = article["input_message_content"]
            assert "Great &lt;" in selected["message_text"]
            assert description in selected["message_text"]
            assert hit.url in selected["message_text"]
            assert selected["link_preview_options"] == {
                "url": hit.thumbnail_url,
                "prefer_large_media": True,
                "show_above_text": True,
            }

        await post({"update_id": 13, "message": message(source_url)})
        initial = format_callback(127, 13, source_url, None)
        repeat = {**initial, "update_id": 128}
        start = sum("درخواست ثبت شد" in text for text, _ in sent)
        await gather(post(initial), post(repeat))
        assert sum("درخواست ثبت شد" in text for text, _ in sent) == start + 1
        markup = next(
            keys for text, keys in reversed(sent) if "درخواست ثبت شد" in text
        )
        status_key = loads(markup)["inline_keyboard"][0][0]
        status_button = status_key["callback_data"]
        assert status_key["style"] == "success"
        assert status_key["text"].startswith("📥 ")

        relay = create_relay_app(pg)
        events = create_events_app(pg, providers=(Fixtures(),))
        await relay.start()
        stack.push_async_callback(relay.stop)
        await events.start()
        stack.push_async_callback(events.stop)

        broker, beat = create_scheduler(pg, providers=(Fixtures(),))
        broker.is_worker_process = True
        await broker.startup()
        stack.push_async_callback(broker.shutdown)
        (schedules,) = beat.sources
        await schedules.startup()
        stack.push_async_callback(schedules.shutdown)
        receiver = Receiver(broker, run_startup=False, max_async_tasks=1)
        stop = Event()
        listener = create_task(receiver.listen(stop))

        async def stop_worker() -> None:
            stop.set()
            await wait_for(listener, timeout=10)

        stack.push_async_callback(stop_worker)
        (task,) = [
            it
            for it in await schedules.get_schedules()
            if it.task_name == deliver_files.name
        ]
        async with timeout(15):
            while not any("در حال دانلود فایل" in text for _, text in edits):
                await beat.on_ready(schedules, task)
                await sleep(0.3)
        assert any(
            id == 10
            and "42٪" in text
            and "13 ثانیه" in text
            and '<tg-time unix="' in text
            for id, text in edits
        )
        download_complete = True
        async with timeout(15):
            while not any("در حال ذخیرهٔ فایل" in text for _, text in edits):
                await beat.on_ready(schedules, task)
                await sleep(0.3)
        transfer_permitted.set()
        async with timeout(20):
            while len(uploads) < 2:
                await beat.on_ready(schedules, task)
                await sleep(0.3)

        assert uploads == [payload, payload]
        assert len(downloaded) == 2
        assert set(selected_formats) == {
            OutputFormat.VIDEO_720,
            OutputFormat.AUDIO,
        }
        profile = await client.get(
            "/admin/bot-users",
            headers=admin_headers,
            params={"telegram_user_id": actor["id"]},
        )
        (owner,) = profile.json()["data"]
        stats_path = f"/admin/bot-users/{owner['id']}/stats"
        expected = [
            {
                "channel": "youtube",
                "download_count": 2,
                "download_bytes": 2 * len(payload),
            }
        ]
        async with timeout(10):
            while True:
                stats = await client.get(stats_path, headers=admin_headers)
                assert stats.status_code == 200, stats.text
                if stats.json().get("data") == expected:
                    break
                await sleep(0.1)
        assert [text for text, _ in sent].count("1 فایل دریافت شد.") == 2
        async with timeout(5):
            while not any(
                "1 فایل به این گفت‌وگو ارسال شد" in text for _, text in edits
            ):
                await sleep(0.1)
        assert any(
            id == 10 and "در حال ارسال به چت" in text for id, text in edits
        )
        assert len(photos) == 5
        first_document = sent_documents[0]
        assert not deleted_documents
        confirmation = {
            "id": "saved-document",
            "chat_instance": "private",
            "from": actor,
            "data": "padsaved",
            "message": first_document,
        }
        await post(
            {
                "update_id": 120,
                "callback_query": {**confirmation, "from": {**actor, "id": 5}},
            }
        )
        assert not deleted_documents
        await post({"update_id": 121, "callback_query": confirmation})
        assert deleted_documents == [first_document["message_id"]]
        await post(
            {
                "update_id": 14,
                "callback_query": {
                    "id": "status",
                    "chat_instance": "private",
                    "from": actor,
                    "data": status_button,
                    "message": message("request", **{"from": bot_user}),
                },
            }
        )
        assert "ارسال شد" in sent[-1][1]
        await beat.on_ready(schedules, task)
        await sleep(0.2)
        assert uploads == [payload, payload]
        assert (await client.get(stats_path, headers=admin_headers)).json()[
            "data"
        ] == expected

        await post({"update_id": 16, "message": message(partial_url)})
        await post(
            format_callback(129, 16, partial_url, OutputFormat.ORIGINAL)
        )
        async with timeout(20):
            while not refused:
                await beat.on_ready(schedules, task)
                await sleep(0.2)
        assert uploads == [payload] * 3
        assert refused == [payload]
        expected[0]["download_count"] = 3
        expected[0]["download_bytes"] = 3 * len(payload)
        async with timeout(10):
            while True:
                stats = await client.get(stats_path, headers=admin_headers)
                assert stats.status_code == 200, stats.text
                if stats.json().get("data") == expected:
                    break
                await sleep(0.1)

        settings = await client.put(
            f"/admin/telegram/bots/{bot_id}/settings",
            headers=admin_headers,
            json={
                "name": "Test bot",
                "delete_after_save": True,
                "ph_delete_after_seconds": 2,
            },
        )
        assert settings.status_code == 200, settings.text
        await relay.stop()
        ph_url = "https://files.example.test/original.bin"
        await post(
            {"update_id": 145, "message": message(f"{ph_url}\n{source_url}")}
        )
        async with timeout(15):
            while len(sent_documents) < 5:
                await beat.on_ready(schedules, task)
                await sleep(0.2)
        ph_document, youtube_document = sent_documents[-2:]
        assert "2 ثانیه" in str(ph_document["caption"])
        assert "caption" not in youtube_document
        assert deleted_documents == [first_document["message_id"]]

        database = await app.state.dishka_container.get(
            DBConnection[PGUnitOfWork]
        )
        async with database.engine.connect() as connection:
            timers = await connection.execute(
                select(pending.c.next_attempt_at, pending.c.timer_id).where(
                    pending.c.queue == BrokerConfig.expiry_subject
                )
            )
            deadline, timer_id = timers.one()
        assert (
            timer_id == f"{bot_id}:{actor['id']}:{ph_document['message_id']}"
        )
        assert deadline >= datetime.fromtimestamp(
            int(str(ph_document["date"])), UTC
        ) + timedelta(seconds=2)

        relay = create_relay_app(pg)
        await relay.start()
        stack.push_async_callback(relay.stop)
        async with timeout(10):
            while len(deleted_documents) < 2:
                await sleep(0.1)
        assert deleted_documents == [
            first_document["message_id"],
            ph_document["message_id"],
        ]

        content = await client.put(
            f"/admin/telegram/bots/{bot_id}/content",
            headers=admin_headers,
            json={
                "texts": {
                    "welcome_markdown": (
                        "![🦋](tg://emoji?id=5368324170671202286)\n\n"
                        "| قابلیت | شرح |\n|---|---|\n| دانلود | فایل اصلی |"
                    )
                }
            },
        )
        assert content.status_code == 200
        await post({"update_id": 146, "message": message("/start")})
        assert sent[-2][0] == "rich"
        assert "<b>دانلود</b> · فایل اصلی" in sent[-1][0]
        assert '<tg-emoji emoji-id="5368324170671202286">' in sent[-1][0]

        member = {
            "id": 671123895,
            "is_bot": False,
            "first_name": "Group Reader",
        }
        installer = {
            "id": 671123896,
            "is_bot": False,
            "first_name": "Channel Admin",
        }
        shared = {
            "update_id": 147,
            "message": {
                "message_id": 27,
                "date": 2000000000,
                "chat": group,
                "from": member,
                "message_thread_id": 21,
                "is_topic_message": True,
                "caption": "Video",
                "caption_entities": [
                    {
                        "type": "text_link",
                        "offset": 0,
                        "length": 5,
                        "url": source_url,
                    }
                ],
            },
        }
        await post(shared)
        await post(shared)

        channel_post = {
            "channel_post": {
                "message_id": 28,
                "date": 2000000000,
                "chat": channel,
                "sender_chat": channel,
                "text": source_url,
            }
        }
        replies = len(sent)
        await post({"update_id": 148, **channel_post})
        assert len(sent) == replies
        left = {"status": "left", "user": bot_user}
        promoted = {
            "status": "administrator",
            "user": bot_user,
            "can_be_edited": False,
            "is_anonymous": False,
            "can_manage_chat": True,
            "can_post_messages": True,
            "can_delete_messages": False,
            "can_manage_video_chats": False,
            "can_restrict_members": False,
            "can_promote_members": False,
            "can_change_info": False,
            "can_invite_users": False,
            "can_post_stories": False,
            "can_edit_stories": False,
            "can_delete_stories": False,
            "can_send_welcome_messages": False,
        }
        added = {
            "update_id": 149,
            "my_chat_member": {
                "chat": channel,
                "from": installer,
                "date": 2000000000,
                "old_chat_member": left,
                "new_chat_member": promoted,
            },
        }
        await post(added)
        await post({"update_id": 150, **channel_post})
        async with timeout(20):
            while len(shared_documents) < 2:
                await beat.on_ready(schedules, task)
                await sleep(0.2)
        assert set(shared_documents) == {
            (group["id"], "21", 27),
            (channel["id"], None, 28),
        }
        assert uploads[-2:] == [payload, payload]

        connected = added["my_chat_member"]
        await post(
            {
                "update_id": 151,
                "my_chat_member": {
                    **connected,
                    "old_chat_member": promoted,
                    "new_chat_member": left,
                },
            }
        )
        await post(added)
        replies = len(sent)
        await post({"update_id": 152, **channel_post})
        assert len(sent) == replies
        await post(
            {
                "update_id": 153,
                "my_chat_member": {
                    **connected,
                    "chat": group,
                    "new_chat_member": {"status": "member", "user": bot_user},
                },
            }
        )
        chat_post = {
            "message_id": 29,
            "date": 2000000000,
            "chat": group,
            "sender_chat": group,
            "text": source_url,
            "message_thread_id": 21,
            "is_topic_message": True,
        }
        await post({"update_id": 154, "message": chat_post})
        async with timeout(20):
            while len(shared_documents) < 3:
                await beat.on_ready(schedules, task)
                await sleep(0.2)
        assert shared_documents[-1] == (group["id"], "21", 29)
        replies = len(sent)
        await post(
            {
                "update_id": 155,
                "message": {
                    **chat_post,
                    "is_automatic_forward": True,
                    "sender_chat": channel,
                },
            }
        )
        assert len(sent) == replies

        for user, credited in ((member, 1), (installer, 0)):
            profile = await client.get(
                "/admin/bot-users",
                headers=admin_headers,
                params={"telegram_user_id": user["id"]},
            )
            (observed,) = profile.json()["data"]
            assert observed["last_started_at"] is None
            async with timeout(10):
                while True:
                    usage = await client.get(
                        f"/admin/bot-users/{observed['id']}/stats",
                        headers=admin_headers,
                    )
                    assert usage.status_code == 200, usage.text
                    actual = sum(
                        item["download_count"]
                        for item in usage.json().get("data", [])
                    )
                    if actual == credited:
                        break
                    await sleep(0.1)

        unavailable = True
        failed_reply = await client.post(
            path,
            headers=headers,
            json={"update_id": 15, "message": message("/help")},
        )
        assert failed_reply.status_code == 502
        assert token not in failed_reply.text
