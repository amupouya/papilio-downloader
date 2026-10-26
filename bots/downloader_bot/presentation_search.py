from html import escape
from urllib.parse import urlsplit
from uuid import UUID

from aiogram.types import InlineKeyboardButton as Button
from aiogram.types import (
    InlineKeyboardMarkup,
    InlineQueryResultArticle,
    InlineQueryResultPhoto,
    InputTextMessageContent,
    LinkPreviewOptions,
)

from downloader_bot.domain.live_search import PREFIXES
from downloader_bot.presentation import digits
from downloader_contracts.search import SearchHit, SearchPlatform, SearchView

PLATFORMS = {
    SearchPlatform.YOUTUBE: "▶️ YouTube",
    SearchPlatform.SOUNDCLOUD: "☁️ SoundCloud",
    SearchPlatform.PINTEREST: "📌 Pinterest",
}


SEARCH_INTRO = (
    "🦋 <b>پاپیلیو • جست‌وجو</b>\n\n"
    "آهنگ یا ویدیوی بعدیت رو پیدا کن.\n"
    "<blockquote>نام آهنگ، هنرمند یا موضوع را بنویس؛\n"
    "نتیجه را انتخاب کن و با کیفیت دلخواه بگیر.</blockquote>\n\n"
    "از کجا شروع کنیم؟"
)


def platform_picker(inline_enabled: bool = False) -> InlineKeyboardMarkup:
    prefixes = {value: key for key, value in PREFIXES.items()}
    buttons = [
        [
            Button(
                text=name,
                style="primary",
                switch_inline_query_current_chat=(
                    prefixes[platform] + " " if inline_enabled else None
                ),
                callback_data=None
                if inline_enabled
                else f"ps:source:{platform}",
            )
        ]
        for platform, name in PLATFORMS.items()
    ]
    buttons.append([Button(text="🦋 خانه", callback_data="menu:home")])
    return InlineKeyboardMarkup(inline_keyboard=buttons)


def results_card(page: SearchView) -> tuple[str, InlineKeyboardMarkup]:
    title = (
        f"{PLATFORMS[page.platform]} • <b>نتایج جست‌وجو</b>\n"
        f"<blockquote>{escape(page.query[:80])}</blockquote>"
    )
    lines, buttons = [], []
    id = UUID(page.id).hex
    for index, row in enumerate(page.results, page.offset):
        duration = ""
        if row.duration is not None and row.duration <= 604800:
            minutes, seconds = divmod(int(row.duration), 60)
            duration = f" · {minutes}:{seconds:02}"
        creator = f"\n{escape(row.creator[:40])}" if row.creator else ""
        lines.append(
            f"<b>{digits(index + 1)} · {escape(row.title[:65])}</b>"
            f"{creator}{duration}"
        )
        buttons.append(
            [
                Button(
                    text=f"{digits(index + 1)} · {row.title[:35]}",
                    style="primary",
                    callback_data=f"ps:pick:{id}:{index}",
                )
            ]
        )
    if not lines:
        lines.append("نتیجه‌ای در این صفحه پیدا نشد.")
    navigation = []
    if page.previous_id:
        navigation.append(
            Button(
                text="قبلی ◀️",
                callback_data=f"ps:page:{UUID(page.previous_id).hex}:{page.previous_offset}",
            )
        )
    if page.has_next:
        next_offset = page.offset + 5 if page.results else page.offset
        navigation.append(
            Button(text="▶️ بعدی", callback_data=f"ps:page:{id}:{next_offset}")
        )
    if navigation:
        buttons.append(navigation)
    buttons.append([Button(text="🔎 جست‌وجوی تازه", callback_data="ps:home")])
    text = title + "\n\n" + "\n\n".join(lines)
    text += "\n\n🎚 یک نتیجه را انتخاب کن؛ کیفیت در گام بعدی."
    return text, InlineKeyboardMarkup(inline_keyboard=buttons)


def search_error(code: str) -> str:
    return {
        "search_busy": (
            "⏳ جست‌وجوی دیگری در حال انجام است؛ چند ثانیه بعد دوباره بزن."
        ),
        "search_expired": "⌛ این نتیجه منقضی شده؛ دوباره جست‌وجو کن.",
        "search_collection_unavailable": (
            "📌 دریافت کامل این پین چندفایلی فعلاً در دسترس نیست."
        ),
        "search_disabled": "🔎 جست‌وجو هنوز روی سرور فعال نشده است.",
    }.get(code, "☁️ منبع جست‌وجو فعلاً پاسخ نداد؛ کمی بعد دوباره امتحان کن.")


def inline_description(row: SearchHit, platform: SearchPlatform) -> str:
    facts = [row.creator[:65]] if row.creator else []
    if row.duration is not None and row.duration <= 604800:
        minutes, seconds = divmod(int(row.duration), 60)
        facts.append(f"⏱ {minutes}:{seconds:02}")
    facts.append(PLATFORMS[platform])
    return " · ".join(facts)


def inline_results(
    page: SearchView, username: str
) -> list[InlineQueryResultArticle | InlineQueryResultPhoto]:
    return [
        inline_result(page, row, index, username)
        for index, row in enumerate(page.results, page.offset)
    ]


def inline_result(
    page: SearchView, row: SearchHit, index: int, username: str
) -> InlineQueryResultArticle | InlineQueryResultPhoto:
    id = UUID(page.id).hex
    content = InputTextMessageContent(
        message_text=(
            f"{PLATFORMS[page.platform]}\n\n"
            f"<b>{escape(row.title[:240])}</b>\n"
            f"{escape((row.creator or '')[:80])}\n\n"
            f'<a href="https://t.me/{username}?start=sp_{id}_{index}">'
            "🎚 انتخاب کیفیت و دریافت</a>"
        ),
        parse_mode="HTML",
        link_preview_options=LinkPreviewOptions(
            is_disabled=row.cover_url is None,
            url=row.cover_url,
            prefer_large_media=bool(row.cover_url),
            show_above_text=bool(row.cover_url),
        ),
    )
    markup = InlineKeyboardMarkup(
        inline_keyboard=[
            [
                Button(
                    text="🎚 انتخاب کیفیت و دریافت",
                    style="primary",
                    url=f"https://t.me/{username}?start=sp_{id}_{index}",
                )
            ]
        ]
    )
    if row.cover_url and urlsplit(row.cover_url).path.lower().endswith(
        (".jpg", ".jpeg")
    ):
        return InlineQueryResultPhoto(
            id=f"{id}_{index}",
            photo_url=row.cover_url,
            thumbnail_url=row.cover_url,
            title=row.title[:180],
            description=inline_description(row, page.platform),
            input_message_content=content,
            reply_markup=markup,
        )
    return InlineQueryResultArticle(
        id=f"{id}_{index}",
        title=row.title[:180],
        thumbnail_url=row.cover_url,
        description=inline_description(row, page.platform),
        input_message_content=content,
        reply_markup=markup,
    )
