from aiogram.enums import ParseMode
from aiogram.types import Message

from src.apps.core.downloader.links.app.interfaces.formats import (
    IFormatOptions,
)
from src.apps.core.downloader.links.domain.errors import LinkError
from src.apps.core.media.formats.domain.options import OutputFormat
from src.apps.core.users.profiles.app.interfaces.queries import IUserProfiles
from src.apps.telegram.content.app.interfaces.photos import ITelegramPhoto
from src.apps.telegram_ui.deliveries.app.interfaces.records import (
    ITelegramRequests,
)
from src.apps.telegram_ui.deliveries.domain.requests import DeliveryRequestKey
from src.apps.telegram_ui.interaction.app.interfaces.views import ITelegramHome
from src.apps.telegram_ui.interaction.domain.copy import CopyKey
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
) -> None:
    profile = await profiles.find_by_telegram_id(user_id)
    if profile is None:
        buttons = await home.appearance(bot_id)
        await message.answer(buttons.text(CopyKey.START_REQUIRED)[:4096])
        return
    try:
        offer = formats.for_text(text) if formats is not None else None
        if offer is not None and len(offer.url) <= 2048:
            appearance = await home.appearance(bot_id)
            await FormatCard.offer(message, offer, update_id, appearance)
            return
        submission = await requests.submit(
            bot_id,
            profile,
            DeliveryRequestKey("update", update_id),
            text,
            output_format=output_format,
        )
    except LinkError:
        buttons = await home.appearance(bot_id)
        await message.answer(buttons.text(CopyKey.LINKS_INVALID)[:4096])
    else:
        buttons = await home.appearance(bot_id)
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
            if result.accepted and (cover := buttons.images.get("download")):
                await send_bot_photo(message, bot_id, cover, photos)
            await message.answer(
                DeliveryCard.accepted(result, buttons),
                parse_mode=ParseMode.HTML,
                reply_markup=keys,
            )
