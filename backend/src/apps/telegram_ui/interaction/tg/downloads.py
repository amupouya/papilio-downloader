from html import escape

from aiogram.enums import MessageEntityType, ParseMode
from aiogram.types import Message

from src.apps.core.downloader.links.app.interfaces.formats import (
    IFormatOptions,
)
from src.apps.core.downloader.links.domain.errors import LinkError
from src.apps.core.media.formats.domain.enums.format import OutputFormat
from src.apps.core.users.profiles.app.interfaces.reads import IUserProfiles
from src.apps.core.users.profiles.domain.models.db import UserProfileModel
from src.apps.telegram.appearance.content.app.interfaces.photos import (
    ITelegramPhoto,
)
from src.apps.telegram_ui.deliveries.app.interfaces.records import (
    ITelegramRequests,
)
from src.apps.telegram_ui.deliveries.domain.enums.status import DeliveryStatus
from src.apps.telegram_ui.deliveries.domain.models.admission import (
    DeliveryRequestKey,
    SharedDeliveryTarget,
)
from src.apps.telegram_ui.interaction.app.helper.copy import BotCopy
from src.apps.telegram_ui.interaction.app.interfaces.views import ITelegramHome
from src.apps.telegram_ui.interaction.domain.enums.copy import CopyKey
from src.apps.telegram_ui.interaction.tg.drafts import DownloadDraft
from src.apps.telegram_ui.interaction.tg.format_cards import FormatCard
from src.apps.telegram_ui.interaction.tg.photos import send_bot_photo
from src.apps.telegram_ui.interaction.tg.presentation import (
    DeliveryCard,
    SearchCard,
)
from src.apps.telegram_ui.interaction.tg.promotions import PromotionCard


def download_text(message: Message) -> str:
    """Read visible text and Telegram's embedded link destinations."""
    text = message.text or message.caption or ""
    links = [
        entity.url
        for entity in (message.entities or message.caption_entities or ())
        if entity.type == MessageEntityType.TEXT_LINK and entity.url
    ]
    return " ".join((text, *links)).strip()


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
    target: SharedDeliveryTarget | None = None,
    profile: UserProfileModel | None = None,
) -> None:
    if profile is None:
        profile = await profiles.find_by_telegram_id(user_id)
    buttons = await home.appearance(
        bot_id, language_code, telegram_user_id=user_id
    )
    if profile is None or (target is None and profile.last_started_at is None):
        await message.answer(
            BotCopy.text(buttons, CopyKey.START_REQUIRED)[:4096]
        )
        return
    respond = message.reply if target is not None else message.answer
    try:
        offer = formats.for_text(text) if formats is not None else None
        if offer is not None and len(offer.url) <= 2048:
            await FormatCard.offer(message, offer, update_id, buttons)
            return
        async with DownloadDraft.during(
            message, update_id, enabled=not replace_prompt and target is None
        ):
            submission = await requests.submit(
                bot_id,
                profile,
                DeliveryRequestKey("update", update_id),
                text,
                output_format=output_format,
                locale=buttons.locale,
                target=target,
            )
    except LinkError:
        await respond(BotCopy.text(buttons, CopyKey.LINKS_INVALID)[:4096])
    else:
        if submission.membership is not None:
            await PromotionCard.show(
                message,
                bot_id,
                submission.membership,
                photos,
                buttons,
                shared=target is not None,
            )
        elif (result := submission.admission) is not None:
            keys = None
            if target is None:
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
                card = await respond(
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
                    terminal_text = BotCopy.text(
                        buttons, DeliveryCard.labels[status]
                    )
                    await card.edit_text(
                        escape(terminal_text[:180]),
                        parse_mode=ParseMode.HTML,
                        reply_markup=keys,
                    )
                if target is None and (
                    cover := buttons.images.get("download")
                ):
                    await send_bot_photo(message, bot_id, cover, photos)
