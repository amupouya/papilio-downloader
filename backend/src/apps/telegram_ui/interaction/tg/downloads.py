from html import escape

from aiogram.enums import ParseMode
from aiogram.types import Message

from src.apps.core.downloader.links.app.interfaces.formats import (
    IFormatOptions,
)
from src.apps.core.downloader.links.domain.errors import LinkError
from src.apps.core.media.formats.domain.options import OutputFormat
from src.apps.core.users.profiles.app.interfaces.queries import IUserProfiles
from src.apps.telegram.appearance.content.app.interfaces.photos import (
    ITelegramPhoto,
)
from src.apps.telegram.appearance.content.domain.locales import TelegramLocale
from src.apps.telegram_ui.deliveries.app.interfaces.records import (
    ITelegramRequests,
)
from src.apps.telegram_ui.deliveries.domain.requests import DeliveryRequestKey
from src.apps.telegram_ui.deliveries.domain.status import DeliveryStatus
from src.apps.telegram_ui.interaction.app.interfaces.views import ITelegramHome
from src.apps.telegram_ui.interaction.domain.copy import CopyKey
from src.apps.telegram_ui.interaction.tg.drafts import DownloadDraft
from src.apps.telegram_ui.interaction.tg.format_cards import FormatCard
from src.apps.telegram_ui.interaction.tg.photos import send_bot_photo
from src.apps.telegram_ui.interaction.tg.presentation import (
    DeliveryCard,
    SearchCard,
)
from src.apps.telegram_ui.interaction.tg.promotions import PromotionCard


async def submit(
    message: Message,
    text: str,
    user_id: int,
    bot_id: int,
    update_id: int,
    profiles: IUserProfiles,
    requests: ITelegramRequests,
    photos: ITelegramPhoto,
    home: ITelegramHome,
    *,
    formats: IFormatOptions | None = None,
    output_format: OutputFormat | None = None,
    replace_prompt: bool = False,
    language_code: str | None = None,
) -> None:
    profile = await profiles.find_by_telegram_id(user_id)
    if profile is None:
        buttons = await home.appearance(bot_id, language_code)
        await message.answer(buttons.text(CopyKey.START_REQUIRED)[:4096])
        return
    try:
        offer = formats.for_text(text) if formats is not None else None
        if offer is not None and len(offer.url) <= 2048:
            appearance = await home.appearance(bot_id, language_code)
            await FormatCard.offer(message, offer, update_id, appearance)
            return
        async with DownloadDraft.during(
            message, update_id, enabled=not replace_prompt
        ):
            submission = await requests.submit(
                bot_id,
                profile,
                DeliveryRequestKey("update", update_id),
                text,
                output_format=output_format,
                locale=TelegramLocale.choose(language_code),
            )
    except LinkError:
        buttons = await home.appearance(bot_id, language_code)
        await message.answer(buttons.text(CopyKey.LINKS_INVALID)[:4096])
    else:
        buttons = await home.appearance(bot_id, language_code)
        if submission.membership is not None:
            await PromotionCard.show(
                message, bot_id, submission.membership, photos, buttons
            )
        elif (result := submission.admission) is not None:
            keys = (
                DeliveryCard.key(result.id, buttons)
                if result.accepted
                else SearchCard.pick(buttons)
            )
            text = DeliveryCard.accepted(result, buttons)
            card = message
            if replace_prompt and result.accepted:
                await card.edit_text(
                    text, parse_mode=ParseMode.HTML, reply_markup=keys
                )
            else:
                card = await message.answer(
                    text, parse_mode=ParseMode.HTML, reply_markup=keys
                )
            if result.accepted:
                status = await requests.remember_message(
                    bot_id, profile.id, result.id, card.message_id
                )
                if status is not None and status not in (
                    DeliveryStatus.WAITING,
                    DeliveryStatus.SENDING,
                ):
                    terminal_text = buttons.text(DeliveryCard.labels[status])
                    await card.edit_text(
                        escape(terminal_text[:180]),
                        parse_mode=ParseMode.HTML,
                        reply_markup=keys,
                    )
                if cover := buttons.images.get("download"):
                    await send_bot_photo(message, bot_id, cover, photos)
