from html import escape
from uuid import UUID

from aiogram.types import InlineKeyboardButton as Button
from aiogram.types import InlineKeyboardMarkup

from downloader_contracts.search import SearchPlatform, SearchView

PLATFORMS = {
    SearchPlatform.YOUTUBE: "▶️ YouTube",
    SearchPlatform.SOUNDCLOUD: "☁️ SoundCloud",
    SearchPlatform.PINTEREST: "📌 Pinterest",
}


def platform_picker() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [Button(text=name, callback_data=f"ps:source:{platform}")]
            for platform, name in PLATFORMS.items()
        ]
        + [[Button(text="🦋 خانه", callback_data="menu:home")]]
    )


def results_card(page: SearchView) -> tuple[str, InlineKeyboardMarkup]:
    title = (
        f"🔎 <b>{PLATFORMS[page.platform]}</b>\n«{escape(page.query[:80])}»\n"
    )
    lines = []
    buttons = []
    id = UUID(page.id).hex
    for index, row in enumerate(page.results, page.offset):
        duration = ""
        if row.duration is not None:
            minutes, seconds = divmod(int(row.duration), 60)
            duration = f" · {minutes}:{seconds:02}"
        creator = f"\n{escape(row.creator[:40])}" if row.creator else ""
        lines.append(
            f"<b>{index + 1}. {escape(row.title[:65])}</b>{creator}{duration}"
        )
        buttons.append(
            [
                Button(
                    text=f"⬇️ دریافت {index + 1}",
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
            Button(
                text="▶️ بعدی",
                callback_data=f"ps:page:{id}:{next_offset}",
            )
        )
    if navigation:
        buttons.append(navigation)
    buttons.append([Button(text="🔎 جست‌وجوی تازه", callback_data="ps:home")])
    text = (
        title
        + "\n"
        + "\n\n".join(lines)
        + "\n\nکیفیت را پس از انتخاب نتیجه تعیین کن ✨"
    )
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
