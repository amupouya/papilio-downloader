from collections.abc import Sequence
from html import escape

from aiogram.enums import MessageEntityType
from aiogram.types import (
    InlineKeyboardMarkup,
    MessageEntity,
    WebAppInfo,
)

from src.apps.telegram.buttons.domain.enums.keys import (
    ButtonCatalog,
    ButtonKey,
)
from src.apps.telegram.buttons.domain.results.appearance import (
    ButtonAppearances,
)
from src.apps.telegram_ui.deliveries.domain.results.records import (
    DeliveryAccepted,
    DeliveryCheck,
)
from src.apps.telegram_ui.deliveries.domain.status import DeliveryStatus
from src.apps.telegram_ui.interaction.domain.home import Home
from src.apps.telegram_ui.interaction.domain.search import (
    SearchResult,
    SearchSource,
)
from src.apps.telegram_ui.interaction.tg.bindings import (
    DeliveryPick,
    MenuAction,
    ProviderPick,
    ResultPick,
)
from src.apps.telegram_ui.interaction.tg.buttons import ButtonRenderer
from src.apps.telegram_ui.interaction.tg.markdown import TelegramMarkdown


class Menu:
    @staticmethod
    def text(home: Home) -> str:
        welcome = home.welcome or "لینک را همین‌جا بفرست یا از جست‌وجو شروع کن."
        body = (
            TelegramMarkdown.render(welcome, 3400)
            if home.welcome_markdown
            else escape(welcome[:3400])
        )
        return (
            f"🦋 <b>{escape(home.title)}</b>\n"
            f"{escape(home.description or 'دانلود و جست‌وجوی رسانه')}\n\n"
            f"{body}"
        )

    @staticmethod
    def keys(home: Home) -> InlineKeyboardMarkup:
        rows = [
            [
                ButtonRenderer.inline(
                    home.buttons,
                    ButtonKey.SEARCH,
                    "جست‌وجو",
                    callback_data=MenuAction(action="search").pack(),
                )
            ]
        ]
        if home.mini_app_url:
            rows.append(
                [
                    ButtonRenderer.inline(
                        home.buttons,
                        ButtonKey.MINI_APP,
                        "مینی‌اپ",
                        web_app=WebAppInfo(url=home.mini_app_url),
                    )
                ]
            )
        rows.append(
            [
                ButtonRenderer.inline(
                    home.buttons,
                    ButtonKey.HELP,
                    "راهنما",
                    callback_data=MenuAction(action="help").pack(),
                )
            ]
        )
        return InlineKeyboardMarkup(inline_keyboard=rows)

    @staticmethod
    def help(home: Home) -> str:
        help_text = home.help_text or Menu.default_help
        body = (
            TelegramMarkdown.render(help_text, 4000)
            if home.help_markdown
            else escape(help_text[:4000])
        )
        return f"📘 <b>راهنما</b>\n\n{body}"

    default_help = (
        "۱٫ لینک رسانه را بفرست. می‌توانی چند لینک را در یک پیام بفرستی.\n"
        "۲٫ برای پیدا کردن رسانه، جست‌وجو و سپس منبع را انتخاب کن.\n"
        "۳٫ بعد از آماده‌شدن، فایل در همین چت ارسال می‌شود."
    )

    @staticmethod
    def back(buttons: ButtonAppearances) -> InlineKeyboardMarkup:
        return InlineKeyboardMarkup(
            inline_keyboard=[
                [
                    ButtonRenderer.inline(
                        buttons,
                        ButtonKey.BACK,
                        "منوی اصلی",
                        callback_data=MenuAction(action="home").pack(),
                    )
                ]
            ]
        )


class SearchCard:
    labels = {
        SearchSource.YOUTUBE: "YouTube",
        SearchSource.SOUNDCLOUD: "SoundCloud",
        SearchSource.PINTEREST: "Pinterest",
    }
    keys = {
        SearchSource.YOUTUBE: ButtonKey.SEARCH_YOUTUBE,
        SearchSource.SOUNDCLOUD: ButtonKey.SEARCH_SOUNDCLOUD,
        SearchSource.PINTEREST: ButtonKey.SEARCH_PINTEREST,
    }

    @classmethod
    def pick(cls, buttons: ButtonAppearances) -> InlineKeyboardMarkup:
        rows = [
            [
                ButtonRenderer.inline(
                    buttons,
                    cls.keys[source],
                    title,
                    callback_data=ProviderPick(source=source).pack(),
                )
            ]
            for source, title in cls.labels.items()
        ]
        return InlineKeyboardMarkup(
            inline_keyboard=rows + Menu.back(buttons).inline_keyboard
        )

    @classmethod
    def prompt(cls, source: SearchSource) -> str:
        emoji = ButtonCatalog.by_key[cls.keys[source]].default_emoji
        return (
            f"🔎 {emoji} {cls.labels[source]}\n"
            "عبارت جست‌وجو را در پاسخ به همین پیام بفرست."
        )

    @classmethod
    def source_from_prompt(cls, text: str) -> SearchSource | None:
        return next(
            (source for source in cls.labels if text == cls.prompt(source)),
            None,
        )

    @staticmethod
    def text(source: str, hits: tuple[SearchResult, ...]) -> str:
        lines = [f"🔎 <b>نتایج {escape(source)}</b>", ""]
        for index, hit in enumerate(hits, 1):
            title = escape(hit.title[:125])
            href = escape(hit.url, quote=True)
            line = f'{index:02d}  <a href="{href}">{title}</a>'
            if hit.artist:
                line += f"\n       <i>{escape(hit.artist[:80])}</i>"
            if hit.duration_seconds is not None and hit.duration_seconds >= 0:
                minute, second = divmod(int(hit.duration_seconds), 60)
                line += f"  ·  <code>{minute}:{second:02d}</code>"
            lines.extend((line, ""))
        return "\n".join(lines).rstrip()

    @staticmethod
    def actions(
        count: int, buttons: ButtonAppearances
    ) -> InlineKeyboardMarkup:
        picks = [
            ButtonRenderer.inline(
                buttons,
                ButtonKey.SEARCH_PICK,
                str(index + 1),
                callback_data=ResultPick(index=index).pack(),
            )
            for index in range(count)
        ]
        rows = [picks[i : i + 3] for i in range(0, len(picks), 3)]
        rows.append(
            [
                ButtonRenderer.inline(
                    buttons,
                    ButtonKey.SEARCH_AGAIN,
                    "جست‌وجوی تازه",
                    callback_data=MenuAction(action="search").pack(),
                )
            ]
        )
        return InlineKeyboardMarkup(inline_keyboard=rows)

    @staticmethod
    def link(entities: Sequence[MessageEntity], index: int) -> str | None:
        links = [
            item.url
            for item in entities
            if item.type == MessageEntityType.TEXT_LINK
        ]
        return links[index] if 0 <= index < len(links) else None


class DeliveryCard:
    labels = {
        DeliveryStatus.WAITING: "در صف یا در حال آماده‌سازی",
        DeliveryStatus.SENDING: "در حال ارسال به چت",
        DeliveryStatus.SENT: "ارسال شد",
        DeliveryStatus.PARTIAL: "بخشی از فایل‌ها ارسال شدند",
        DeliveryStatus.EMPTY: "درخواست قابل دانلودی ثبت نشد",
        DeliveryStatus.FAILED: "فایلی ارسال نشد",
        DeliveryStatus.UNKNOWN: "نتیجهٔ ارسال هنوز قطعی نیست",
    }

    @staticmethod
    def accepted(result: DeliveryAccepted) -> str:
        if not result.accepted:
            outcome = (
                "لینک قابل دانلودی پیدا نشد. "
                "یک لینک رسانه بفرست یا «جست‌وجو» را انتخاب کن."
            )
        else:
            extra = (
                f"\n{result.rejected} لینک قابل دریافت نبود."
                if result.rejected
                else ""
            )
            outcome = (
                f"📥 <b>درخواست ثبت شد</b>\n\n"
                f"{result.accepted} لینک در صف آماده‌سازی است.{extra}\n"
                f"کد پیگیری <code>{result.id}</code>"
            )
        return outcome

    @staticmethod
    def key(id: int, buttons: ButtonAppearances) -> InlineKeyboardMarkup:
        return InlineKeyboardMarkup(
            inline_keyboard=[
                [
                    ButtonRenderer.inline(
                        buttons,
                        ButtonKey.DOWNLOAD_STATUS,
                        "وضعیت درخواست",
                        callback_data=DeliveryPick(id=id).pack(),
                    )
                ]
            ]
        )

    @classmethod
    def status(cls, check: DeliveryCheck) -> str:
        return (
            f"{cls.labels[check.status]} · "
            f"{check.ready} از {check.total} لینک آماده"
        )
