import asyncio
import secrets

from aiohttp import web
from pydantic import ValidationError

from downloader_bot.config.settings import BotSettings
from downloader_bot.interfaces import (
    IDocumentDelivery,
    IProgressMessages,
    IReminderTransport,
    IStarRecovery,
    IUserNotices,
)
from downloader_bot.music_interfaces import IMusicCards
from downloader_contracts.api import DeliveryRequest, Notice, ProgressNotice
from downloader_contracts.music import RecognitionNotice
from downloader_contracts.reminders import MembershipRequest, ReminderRequest


class Gateway:
    def __init__(
        self,
        delivery: IDocumentDelivery,
        notices: IUserNotices,
        settings: BotSettings,
        progress: IProgressMessages,
        stars: IStarRecovery | None = None,
        music_cards: IMusicCards | None = None,
        reminders: IReminderTransport | None = None,
    ):
        self.reminders = reminders
        self.delivery, self.notices, self.settings = (
            delivery,
            notices,
            settings,
        )
        self.progress = progress
        self.stars = stars
        self.music_cards = music_cards
        self.progress_tasks: set[asyncio.Task[bool]] = set()
        self.ready = False
        self.app = web.Application(client_max_size=1024 * 1024)
        self.app.add_routes(
            [
                web.get("/health", self.health),
                web.post(
                    "/internal/reminders/membership", self.reminder_membership
                ),
                web.post("/internal/reminders/send", self.reminder_send),
                web.post("/internal/stars/reconcile", self.reconcile_stars),
                web.post("/internal/deliver", self.send),
                web.post("/internal/notice", self.notice),
                web.post("/internal/progress", self.update_progress),
                web.post("/internal/recognition", self.recognition),
            ]
        )
        self.app.on_cleanup.append(self.close_progress)

    def progress_done(self, task: asyncio.Task[bool]) -> None:
        self.progress_tasks.discard(task)
        if not task.cancelled():
            task.exception()

    async def close_progress(self, app: web.Application) -> None:
        pending = tuple(self.progress_tasks)
        for task in pending:
            task.cancel()
        await asyncio.gather(*pending, return_exceptions=True)

    def authenticate(self, request: web.Request) -> None:
        if not secrets.compare_digest(
            request.headers.get("X-Service-Key", "").encode(
                "utf-8", errors="surrogatepass"
            ),
            self.settings.service_key.get_secret_value().encode("utf-8"),
        ):
            raise web.HTTPUnauthorized()

    async def health(self, request: web.Request):
        return web.json_response(
            {"ready": self.ready, "release": self.settings.release},
            status=200 if self.ready else 503,
        )

    async def send(self, request: web.Request):
        self.authenticate(request)
        try:
            body = DeliveryRequest.model_validate(await request.json())
        except (ValueError, ValidationError):
            raise web.HTTPBadRequest() from None
        result = await self.delivery.send(body)
        return web.json_response(result.model_dump())

    async def recognition(self, request: web.Request):
        self.authenticate(request)
        try:
            body = RecognitionNotice.model_validate(await request.json())
        except (ValueError, ValidationError):
            raise web.HTTPBadRequest() from None
        if self.music_cards is None:
            raise web.HTTPServiceUnavailable()
        updated = await self.music_cards.show(body)
        return web.json_response({"updated": updated})

    async def notice(self, request: web.Request):
        self.authenticate(request)
        try:
            body = Notice.model_validate(await request.json())
            notified = await self.notices.notice(body)
        except Exception:
            return web.json_response({"notified": False})
        return web.json_response({"notified": notified})

    async def update_progress(self, request: web.Request):
        self.authenticate(request)
        try:
            body = ProgressNotice.model_validate(await request.json())
        except ValueError:
            raise web.HTTPBadRequest() from None
        if len(self.progress_tasks) >= 16:
            return web.json_response({"accepted": False}, status=202)
        task = asyncio.create_task(self.progress.update(body))
        self.progress_tasks.add(task)
        task.add_done_callback(self.progress_done)
        return web.json_response({"accepted": True}, status=202)

    async def reconcile_stars(self, request: web.Request):
        self.authenticate(request)
        if self.stars is None:
            raise web.HTTPServiceUnavailable()
        try:
            async with asyncio.timeout(23):
                await self.stars.recover_once()
        except Exception:
            return web.json_response({"reconciled": False}, status=503)
        return web.json_response({"reconciled": True})

    async def reminder_membership(self, request: web.Request):
        self.authenticate(request)
        if self.reminders is None:
            raise web.HTTPServiceUnavailable()
        try:
            body = MembershipRequest.model_validate(await request.json())
        except ValueError:
            raise web.HTTPBadRequest() from None
        result = await self.reminders.membership(body.owner_id, body.channel)
        return web.json_response(result.model_dump())

    async def reminder_send(self, request: web.Request):
        self.authenticate(request)
        if self.reminders is None:
            raise web.HTTPServiceUnavailable()
        try:
            body = ReminderRequest.model_validate(await request.json())
        except ValueError:
            raise web.HTTPBadRequest() from None
        result = await self.reminders.send(body)
        return web.json_response(result.model_dump())
