import secrets

from aiogram import Bot
from aiohttp import web
from pydantic import ValidationError

from downloader_bot.config.settings import BotSettings
from downloader_bot.infra.telegram import TelegramDelivery
from downloader_bot.presentation import error_text
from downloader_contracts.api import DeliveryRequest, Notice


class Gateway:
    def __init__(
        self, delivery: TelegramDelivery, bot: Bot, settings: BotSettings
    ):
        self.delivery, self.bot, self.settings = delivery, bot, settings
        self.ready = False
        self.app = web.Application(client_max_size=4096)
        self.app.add_routes(
            [
                web.get("/health", self.health),
                web.post("/internal/deliver", self.send),
                web.post("/internal/notice", self.notice),
            ]
        )

    def authenticate(self, request: web.Request) -> None:
        if not secrets.compare_digest(
            request.headers.get("X-Service-Key", ""),
            self.settings.service_key.get_secret_value(),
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

    async def notice(self, request: web.Request):
        self.authenticate(request)
        try:
            body = Notice.model_validate(await request.json())
            await self.bot.send_message(
                body.owner_id, error_text(body.error), request_timeout=10
            )
        except Exception:
            return web.json_response({"notified": False})
        return web.json_response({"notified": True})
