"""Public media metadata and presentation support."""

from html import escape

from downloader_bot.domain.screens import Button, Screen
from downloader_contracts.media import MediaMetadata

LABELS = {
    "cover_status": "🖼 کاور",
    "captured_at": "🕒 زمان دریافت اطلاعات",
    "source_id": "🔖 شناسه رسانه",
    "author_id": "👤 شناسه منتشرکننده",
    "channel_id": "📣 شناسه کانال",
    "shares": "↗️ اشتراک‌گذاری",
    "saves": "🔖 ذخیره",
    "downloads": "⬇️ دریافت",
    "dislikes": "👎 نپسندیدن",
    "title": "🎬 عنوان",
    "description": "📝 کپشن",
    "author": "👤 منتشرکننده",
    "published_at": "📅 انتشار",
    "duration": "⏱ مدت (ثانیه)",
    "width": "↔️ عرض",
    "height": "↕️ ارتفاع",
    "likes": "❤️ لایک",
    "comments": "💬 نظر",
    "views": "👁 بازدید",
    "reposts": "🔁 بازنشر",
    "album": "💿 آلبوم",
    "track": "🎵 آهنگ",
    "artist": "🎤 هنرمند",
    "artists": "🎤 هنرمندان",
    "license": "📄 مجوز",
    "language": "🌐 زبان",
    "location": "📍 مکان",
    "channel": "📣 کانال",
    "availability": "🔓 دسترسی",
    "release_date": "📅 تاریخ انتشار",
    "series": "📺 مجموعه",
    "season": "📺 فصل",
    "track_number": "🔢 شماره آهنگ",
    "disc_number": "💿 شماره دیسک",
    "followers": "👥 دنبال‌کننده",
    "age_limit": "🔞 رده سنی",
    "tags": "🏷 برچسب‌ها",
    "categories": "🗂 دسته‌ها",
}


def caption_facts(media: MediaMetadata) -> str:
    lines = [f"<b>{escape(media.provider.title())}</b>"]
    if media.title:
        lines.append(escape(media.title[:120]))
    if media.author:
        lines.append("👤 " + escape(media.author[:60]))
    stats = []
    for key, icon in (("likes", "❤️"), ("comments", "💬"), ("views", "👁")):
        value = getattr(media, key)
        if value is not None:
            stats.append(f"{icon} {value:,}")
    if stats:
        lines.append("  ·  ".join(stats))
    if media.description:
        lines.append(
            escape(media.description[:160])
            + ("…" if len(media.description) > 160 else "")
        )
    return "\n".join(lines)


def detail_pages(media: MediaMetadata) -> list[str]:
    values = media.model_dump(
        exclude={"version", "cover_jpeg", "facts", "provider"}
    )
    values.update(media.facts)
    blocks = ["🦋 پاپیلیو · " + media.provider.title()]
    for key, value in values.items():
        if key == "cover_status":
            value = {
                "available": "در دسترس",
                "not_provided": "منبع تصویری ارائه نکرد",
                "unavailable": "در زمان دریافت، تصویر دریافت نشد",
            }.get(value, value)
        if value is not None:
            blocks.append(f"{LABELS.get(key, key)}\n{value}")
    # Telegram counts text after parsing entities; 1800 code points fit even
    # when every character uses two UTF-16 units. Escape each complete page.
    text = "\n\n".join(blocks)
    return [escape(text[i : i + 1800]) for i in range(0, len(text), 1800)]


def details_screen(
    media: MediaMetadata, job: str, index: int, page: int
) -> Screen:
    pages = detail_pages(media)
    page = min(max(page, 0), len(pages) - 1)
    controls = []
    if page:
        controls.append(
            Button("→ قبلی", f"md:{job}:{index}:{page - 1}", "primary")
        )
    if page + 1 < len(pages):
        controls.append(
            Button("بعدی ←", f"md:{job}:{index}:{page + 1}", "primary")
        )
    return Screen(
        f"<b>اطلاعات رسانه · {page + 1}/{len(pages)}</b>\n\n" + pages[page],
        (tuple(controls),) if controls else (),
    )
