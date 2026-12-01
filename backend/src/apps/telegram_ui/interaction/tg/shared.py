from aiogram import F, Router
from aiogram.enums import ChatType
from aiogram.types import Message
from dishka.integrations.aiogram import FromDishka, inject

from src.apps.core.downloader.links.app.interfaces.parsers import (
    ITextLinkParser,
)
from src.apps.core.users.profiles.app.interfaces.reads import IUserProfiles
from src.apps.core.users.profiles.app.interfaces.writes import IUserStart
from src.apps.core.users.profiles.domain.dtos.start import BotUserStart
from src.apps.telegram.appearance.content.infra.aiogram.photos import (
    ITelegramPhoto,
)
from src.apps.telegram.connections.chats.app.interfaces import (
    IChatInstallations,
)
from src.apps.telegram_ui.deliveries.app.interfaces.deliveries import (
    ITelegramRequests,
)
from src.apps.telegram_ui.deliveries.domain.models.admission import (
    SharedDeliveryTarget,
)
from src.apps.telegram_ui.interaction.app.interfaces.views import ITelegramHome

from .downloads import download_text, submit


@inject
async def shared_download(
    message: Message,
    local_bot_id: int,
    update_id: int,
    links: FromDishka[ITextLinkParser],
    profiles: FromDishka[IUserProfiles],
    starts: FromDishka[IUserStart],
    connections: FromDishka[IChatInstallations],
    requests: FromDishka[ITelegramRequests],
    photos: FromDishka[ITelegramPhoto],
    home: FromDishka[ITelegramHome],
) -> None:
    """Queue links from a group member or a connected channel post."""
    text = download_text(message)
    if text.startswith("/") or not any(url for _, url in links.extract(text)):
        return

    profile = None
    language = None
    actor = message.from_user
    sender_chat = message.sender_chat
    sent_as_chat = message.chat.type == ChatType.CHANNEL or (
        sender_chat is not None and sender_chat.id == message.chat.id
    )
    if sent_as_chat:
        owner = await connections.profile(local_bot_id, message.chat.id)
        if owner is not None:
            profile = await profiles.find_by_id(owner)
    elif (
        actor is not None and not actor.is_bot and message.sender_chat is None
    ):
        language = actor.language_code
        profile = await profiles.find_by_telegram_id(actor.id)
        if profile is None:
            profile = await starts.observe(
                BotUserStart(
                    telegram_user_id=actor.id,
                    first_name=actor.first_name,
                    last_name=actor.last_name,
                    username=actor.username,
                )
            )
    if profile is not None:
        await submit(
            message,
            text,
            profile.telegram_user_id,
            local_bot_id,
            update_id,
            profiles,
            requests,
            photos,
            home,
            language_code=language,
            target=SharedDeliveryTarget(
                message.chat.id,
                message.message_id,
                thread_id=message.message_thread_id
                if message.is_topic_message
                else None,
                credit_user=not sent_as_chat,
            ),
            profile=profile,
        )


class SharedDownloadRouter(Router):
    def __init__(self) -> None:
        super().__init__(name="papilio.downloader.shared-chats")
        content = F.text | F.caption
        self.message.register(
            shared_download,
            F.chat.type.in_({ChatType.GROUP, ChatType.SUPERGROUP}),
            ~F.is_automatic_forward,
            content,
        )
        self.channel_post.register(shared_download, content)
