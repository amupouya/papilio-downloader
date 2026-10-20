from html import escape

from downloader_bot.domain.screens import Button, Screen
from downloader_bot.presentation import BACK_HOME, digits
from downloader_contracts.music import (
    LyricsView,
    MusicResults,
    MusicTrack,
    RecognitionView,
)


def music_home(recognition_enabled: bool = True) -> Screen:
    if not recognition_enabled:
        return Screen(
            "🎧 <b>موسیقیِ تو</b>\n\n"
            "نام آهنگ، خواننده یا آلبوم را بفرست.\n"
            "متن آهنگ را ببین و نسخهٔ دلخواهت را برای دریافت انتخاب کن.",
            (
                (Button("🔎 جست‌وجوی آهنگ و متن", "mu:search", "primary"),),
                BACK_HOME,
            ),
            "header",
        )
    return Screen(
        "🎧 <b>این چه آهنگیه؟</b>\n\n"
        "یک تکه صدا، ویس یا ویدیو بفرست.\n"
        "برای آهنگ داخل یک لینک، «پیدا کردن آهنگ» را بزن.\n\n"
        "نام آهنگ، خواننده یا آلبوم را هم می‌توانی جست‌وجو کنی.",
        (
            (Button("🎧 پیدا کردن آهنگ", "mu:find", "primary"),),
            (Button("🔎 جست‌وجوی آهنگ و متن", "mu:search"),),
            BACK_HOME,
        ),
        "header",
    )


def track_text(track: MusicTrack) -> str:
    return (
        f"🎵 <b>{escape(track.title[:150])}</b>\n"
        f"🎙 {escape(track.artist[:150])}"
    )


def music_prompt(listen: bool) -> Screen:
    text = (
        "🎧 <b>آهنگش را پیدا کنیم</b>\n\n"
        "لینک اینستاگرام، یوتیوب یا یک فایل صوتی و ویدیویی بفرست.\n"
        "یک تکهٔ واضح از موسیقی کافی است."
        if listen
        else "🔎 <b>دنبال چه آهنگی می‌گردی؟</b>\n\n"
        "نام آهنگ، خواننده یا آلبوم را بفرست."
    )
    return Screen(
        text, ((Button("🎧 جست‌وجوی موسیقی", "mu:home"),), BACK_HOME), "header"
    )


def recognition_screen(value: RecognitionView) -> Screen:
    id = str(value.id)
    if value.matches:
        lines = ["🎧 <b>نسخه‌های قابل دریافت</b>"]
        rows = []
        for index, track in enumerate(value.matches):
            lines.append(
                f"\n{digits(index + 1)} · {escape(track.title[:70])}\n"
                f"{escape(track.artist[:70])}"
            )
            rows.append(
                (
                    Button(
                        f"⬇️ {digits(index + 1)} · دریافت MP3",
                        f"mu:source:{id}:{index}",
                        "primary",
                    ),
                )
            )
        lines.append(
            "\nنسخهٔ دلخواهت را انتخاب کن؛ نام خواننده و نسخه را بررسی کن."
        )
        return Screen("\n".join(lines), (*rows, BACK_HOME))
    if value.status == "matched" and value.track is not None:
        return Screen(
            "🎧 <b>آهنگ شناسایی شد</b>\n\n" + track_text(value.track),
            (
                (
                    Button("📝 متن آهنگ", f"mu:lyrics:{id}"),
                    Button(
                        "⬇️ نسخه‌های قابل دریافت", f"mu:sources:{id}", "primary"
                    ),
                ),
                BACK_HOME,
            ),
        )
    if value.status in {"queued", "processing"}:
        text = (
            "🎧 <b>در حال پیدا کردن آهنگ…</b>\n\n"
            "نتیجه در همین پیام نمایش داده می‌شود."
        )
        if value.operation == "sources":
            text = "🎧 <b>در حال جست‌وجوی نسخه‌های قابل دریافت…</b>"
    elif value.status == "not_found":
        text = (
            "🎧 <b>آهنگ شناسایی نشد</b>\n\n"
            "یک بخش واضح‌تر، با صدای خواننده یا موسیقی بیشتر بفرست."
        )
        if value.operation == "sources":
            text = (
                "🎧 <b>نسخه‌ای برای دریافت پیدا نشد.</b>\n"
                "نام دیگری را امتحان کن."
            )
    else:
        text = (
            "🎧 <b>این بار شناسایی انجام نشد</b>\n\n"
            "دریافت منبع یا سرویس تشخیص در دسترس نبود. "
            "کمی بعد دوباره امتحان کن."
        )
        if value.operation == "sources":
            text = (
                "🎧 <b>جست‌وجوی نسخهٔ قابل دریافت انجام نشد</b>\n\n"
                "منبع جست‌وجو فعلاً پاسخ نداد؛ کمی بعد دوباره امتحان کن."
            )
    return Screen(
        text, ((Button("↻ بررسی نتیجه", f"mu:result:{id}"),), BACK_HOME)
    )


def music_results(value: MusicResults, session: str) -> Screen:
    lines = ["🔎 <b>نتیجهٔ جست‌وجو</b>"]
    rows = []
    for index, track in enumerate(value.tracks):
        lines.append(
            f"\n{digits(index + 1)} · <b>{escape(track.title[:65])}</b>\n"
            f"{escape(track.artist[:60])}"
        )
        rows.append(
            (
                Button(
                    f"{digits(index + 1)} · انتخاب آهنگ",
                    f"mu:pick:{session}:{index}",
                    "primary",
                ),
            )
        )
    if not value.tracks:
        lines.append(
            "\nمنبع جست‌وجو موقتاً در دسترس نیست."
            if value.unavailable
            else "\nنتیجه‌ای پیدا نشد؛ نام آهنگ و خواننده را با هم امتحان کن."
        )
    rows.append(BACK_HOME)
    return Screen("\n".join(lines), tuple(rows))


def lyrics_screen(value: LyricsView, session: str, page: int = 0) -> Screen:
    if value.status != "found":
        return Screen(
            "📝 <b>متن آهنگ در دسترس نیست</b>\n\n"
            + (
                "سرویس متن موقتاً پاسخ نداد."
                if value.status == "unavailable"
                else "برای این نسخه متن پیدا نشد."
            ),
            (BACK_HOME,),
        )
    content = value.text or (
        "🎼 این نسخه بی‌کلام ثبت شده است."
        if value.instrumental
        else "متن موجود نیست."
    )
    pages = lyric_pages(content)
    page = min(max(page, 0), max(0, len(pages) - 1))
    text = (
        f"📝 <b>{escape(value.title[:100])}</b>\n"
        f"{escape(value.artist[:100])}\n\n{escape(pages[page])}\n\n"
        f"<i>منبع: LRCLIB · {digits(page + 1)}/{digits(len(pages))}</i>"
    )
    navigation = []
    if page:
        navigation.append(Button("‹ قبلی", f"mu:l:{session}:{page - 1}"))
    if page + 1 < len(pages):
        navigation.append(Button("بعدی ›", f"mu:l:{session}:{page + 1}"))
    return Screen(
        text, (tuple(navigation), BACK_HOME) if navigation else (BACK_HOME,)
    )


def lyric_pages(content: str) -> list[str]:
    pages = []
    while content:
        end = min(len(content), 1800)
        if end < len(content):
            boundary = content.rfind("\n", 900, end)
            if boundary < 0:
                boundary = content.rfind(" ", 900, end)
            if boundary >= 0:
                end = boundary + 1
        pages.append(content[:end])
        content = content[end:]
    return pages or [""]
