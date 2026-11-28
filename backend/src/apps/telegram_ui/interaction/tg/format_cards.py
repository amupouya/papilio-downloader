from html import escape

from aiogram.enums import ParseMode
from aiogram.types import InlineKeyboardMarkup, LinkPreviewOptions, Message

from src.apps.core.downloader.links.domain.results.formats import FormatOffer
from src.apps.core.media.formats.domain.options import OutputFormat
from src.apps.telegram.buttons.domain.enums.keys import ButtonKey
from src.apps.telegram_ui.interaction.domain.appearance import BotAppearance
from src.apps.telegram_ui.interaction.domain.copy import CopyKey
from src.apps.telegram_ui.interaction.tg.bindings import (
    DefaultFormatPick,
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
        heading = escape(
            appearance.text(CopyKey.DOWNLOAD_FORMAT_PROMPT)[:1800]
        )
        link = escape(appearance.text(CopyKey.INLINE_LINK)[:120])
        keyboard = cls.keys(appearance, offer.choices, request_id=request_id)
        await message.answer(
            f'{heading}\n<a href="{escape(offer.url, quote=True)}">{link}</a>',
            parse_mode=ParseMode.HTML,
            link_preview_options=LinkPreviewOptions(is_disabled=True),
            reply_markup=keyboard,
        )

    @classmethod
    def keys(
        cls,
        appearance: BotAppearance,
        formats: tuple[OutputFormat, ...],
        *,
        request_id: int | None = None,
    ) -> InlineKeyboardMarkup:
        """Render one format menu or the user's default settings keyboard."""
        rows = []
        if request_id is not None:
            rows.append(
                [
                    ButtonRenderer.inline(
                        appearance,
                        ButtonKey.DOWNLOAD_FORMAT_DEFAULT,
                        "پیش‌فرض من",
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
        return InlineKeyboardMarkup(inline_keyboard=rows)

    @staticmethod
    def _label(output: OutputFormat) -> tuple[ButtonKey, str, str | None]:
        if output is OutputFormat.ORIGINAL:
            result = (ButtonKey.DOWNLOAD_FORMAT_ORIGINAL, "فایل اصلی", None)
        elif output is OutputFormat.AUDIO:
            result = (ButtonKey.DOWNLOAD_FORMAT_AUDIO, "صدای اصلی", None)
        elif (height := output.height) is not None:
            result = (
                ButtonKey.DOWNLOAD_FORMAT_VIDEO,
                f"تا {height}p",
                f"{height}p",
            )
        else:
            result = (
                ButtonKey.DOWNLOAD_FORMAT_MP3,
                f"MP3 · {output.bitrate}",
                str(output.bitrate),
            )
        return result
