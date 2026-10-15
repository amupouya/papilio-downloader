from aiogram import F, Router
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message
from pydantic import ValidationError

from downloader_bot.app.preferences import IPreferenceRequests
from downloader_bot.domain.errors import DownloadRequestFailed
from downloader_bot.infra.screens import answer_screen, edit_screen
from downloader_bot.presentation import error_screen
from downloader_bot.presentation_preferences import preferences_screen
from downloader_contracts.preferences import (
    PreferenceModeUpdate,
    PreferenceQualityUpdate,
)


class PreferenceUpdates:
    def __init__(self, requests: IPreferenceRequests):
        self.requests = requests
        self.router = Router(name="preferences")
        self.router.message.filter(F.chat.type == "private")
        self.router.callback_query.filter(F.message.chat.type == "private")
        self.router.message.register(self.show, Command("settings"))
        self.router.callback_query.register(
            self.change,
            F.data.startswith("pref:") | (F.data == "menu:settings"),
        )

    async def show(self, message: Message, state: FSMContext) -> None:
        if message.from_user is None:
            return
        await state.clear()
        try:
            value = await self.requests.preferences(message.from_user.id)
            await answer_screen(message, preferences_screen(value))
        except DownloadRequestFailed as error:
            await answer_screen(message, error_screen(str(error)))

    async def change(self, callback: CallbackQuery, state: FSMContext) -> None:
        await callback.answer()
        message = callback.message
        if (
            not isinstance(message, Message)
            or message.chat.id != callback.from_user.id
        ):
            return
        await state.clear()
        owner = callback.from_user.id
        try:
            if callback.data == "menu:settings":
                value = await self.requests.preferences(owner)
            else:
                parts = (callback.data or "").split(":")
                if len(parts) != 3:
                    return
                if parts[1] == "mode":
                    body = PreferenceModeUpdate.model_validate(
                        {"mode": parts[2]}
                    )
                    value = await self.requests.preference_mode(owner, body)
                elif parts[1] == "quality":
                    quality = PreferenceQualityUpdate.model_validate(
                        {
                            "max_height": None
                            if parts[2] == "auto"
                            else parts[2]
                        }
                    )
                    value = await self.requests.preference_quality(
                        owner, quality
                    )
                else:
                    return
            await edit_screen(message, preferences_screen(value))
        except ValidationError:
            await answer_screen(message, error_screen("invalid_request"))
        except DownloadRequestFailed as error:
            await answer_screen(message, error_screen(str(error)))
