from html import escape

from aiogram.enums import ParseMode
from aiogram.types import InlineKeyboardMarkup, LinkPreviewOptions, Message

from src.apps.core.downloader.download.domain.models.formats import (
    DownloadFormatInspection,
)
from src.apps.core.downloader.links.domain.models.formats import FormatOffer
from src.apps.core.media.formats.domain.enums.format import OutputFormat
from src.apps.telegram.appearance.buttons.domain.enums.keys import ButtonKey
from src.apps.telegram_ui.interaction.app.helper.copy import BotCopy
from src.apps.telegram_ui.interaction.domain.enums.copy import CopyKey
from src.apps.telegram_ui.interaction.domain.models.appearance import (
    BotAppearance,
)
from src.apps.telegram_ui.interaction.tg.bindings import (
    DefaultFormatPick,
    DownloadFormatInspect,
    DownloadFormatPick,
)
from src.apps.telegram_ui.interaction.tg.buttons import ButtonRenderer


class FormatCard:
    @classmethod
    async def offer(
        cls,
        message: Message,
        offer: FormatOffer,
        request_id: int,
        appearance: BotAppearance,
    ) -> None:
        """Display the output choices for the pending URL."""
        keyboard = cls.keys(
            appearance,
            (OutputFormat.ORIGINAL,),
            request_id=request_id,
            inspect_link=True,
        )
        await message.answer(
            cls._text(appearance, CopyKey.DOWNLOAD_FORMAT_PROMPT, offer.url),
            parse_mode=ParseMode.HTML,
            link_preview_options=LinkPreviewOptions(is_disabled=True),
            reply_markup=keyboard,
        )

    @classmethod
    async def show_checked(
        cls,
        message: Message,
        url: str,
        request_id: int,
        appearance: BotAppearance,
        inspected: DownloadFormatInspection,
    ) -> None:
        """Replace the pending card with choices disclosed by the source."""
        key = {
            "available": CopyKey.DOWNLOAD_FORMAT_PROMPT,
            "undisclosed": CopyKey.DOWNLOAD_FORMAT_UNDISCLOSED,
            "unavailable": CopyKey.DOWNLOAD_FORMAT_UNAVAILABLE,
        }[inspected.status]
        await message.edit_text(
            cls._text(appearance, key, url),
            parse_mode=ParseMode.HTML,
            link_preview_options=LinkPreviewOptions(is_disabled=True),
            reply_markup=cls.keys(
                appearance, inspected.choices, request_id=request_id
            ),
        )

    @staticmethod
    def _text(appearance: BotAppearance, key: CopyKey, url: str) -> str:
        heading = escape(BotCopy.text(appearance, key)[:1800])
        label = escape(BotCopy.text(appearance, CopyKey.INLINE_LINK)[:120])
        return f'{heading}\n<a href="{escape(url, quote=True)}">{label}</a>'

    @classmethod
    def keys(
        cls,
        appearance: BotAppearance,
        formats: tuple[OutputFormat, ...],
        *,
        request_id: int | None = None,
        inspect_link: bool = False,
    ) -> InlineKeyboardMarkup:
        """Render one format menu or the user's default settings keyboard."""
        rows = []
        if request_id is not None:
            rows.append(
                [
                    ButtonRenderer.inline(
                        appearance,
                        ButtonKey.DOWNLOAD_FORMAT_DEFAULT,
                        callback_data=DownloadFormatPick(
                            request_id=request_id
                        ).pack(),
                    )
                ]
            )
        variants = []
        for output in formats:
            key, title, variant = cls._label(output)
            action = (
                DefaultFormatPick(output_format=output).pack()
                if request_id is None
                else DownloadFormatPick(
                    request_id=request_id, output_format=output
                ).pack()
            )
            variants.append(
                ButtonRenderer.inline(
                    appearance,
                    key,
                    title,
                    callback_data=action,
                    variant=variant,
                )
            )
        rows.extend(
            variants[index : index + 2] for index in range(0, len(variants), 2)
        )
        if inspect_link and request_id is not None:
            rows.append(
                [
                    ButtonRenderer.inline(
                        appearance,
                        ButtonKey.DOWNLOAD_FORMAT_INSPECT,
                        callback_data=DownloadFormatInspect(
                            request_id=request_id
                        ).pack(),
                    )
                ]
            )
        return InlineKeyboardMarkup(inline_keyboard=rows)

    @staticmethod
    def _label(output: OutputFormat) -> tuple[ButtonKey, str, str | None]:
        if output is OutputFormat.ORIGINAL:
            result = (ButtonKey.DOWNLOAD_FORMAT_ORIGINAL, "", None)
        elif output is OutputFormat.AUDIO:
            result = (ButtonKey.DOWNLOAD_FORMAT_AUDIO, "", None)
        elif (height := output.height) is not None:
            result = (
                ButtonKey.DOWNLOAD_FORMAT_VIDEO,
                f"{height}p",
                f"{height}p",
            )
        else:
            result = (
                ButtonKey.DOWNLOAD_FORMAT_MP3,
                f"MP3 · {output.bitrate}",
                str(output.bitrate),
            )
        return result
