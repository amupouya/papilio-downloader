from html import escape
from urllib.parse import urlsplit

from downloader_bot.domain.screens import Button, Screen
from downloader_contracts.api import DeliveryRequest, JobPage, JobView

COMPLETE_CAPTION = "🦋 پاپیلیو · فایل شما آماده است ✨"


def delivery_caption(request: DeliveryRequest) -> str:
    prefix = COMPLETE_CAPTION
    if request.item_index is not None and request.total_items is not None:
        prefix += (
            "\n📂 فایل "
            + digits(request.item_index + 1)
            + " از "
            + digits(request.total_items)
        )
    if request.source_url is not None:
        source = request.source_url
        # Leave room for Telegram's 1024-character media caption limit.
        attribution = (
            source
            if len(source) <= 700
            else (urlsplit(source).hostname or "منبع مرتبط")
        )
        return (
            prefix
            + "\n🎵 نسخهٔ مرتبط با آهنگ Spotify"
            + "\n🔗 منبع فایل: "
            + attribution
        )
    return prefix


ERRORS = {
    "single_link_required": "در هر پیام فقط یک لینک بفرست تا دانلودش کنم.",
    "storage_full": "فضای دریافت فعلاً پر است؛ کمی بعد دوباره لینک را بفرست.",
    "unsafe_url": "این آدرس قابل دریافت نیست. یک لینک عمومی بفرست.",
    "busy": "چند دانلود در جریان است؛ کمی بعد نوبت لینک جدید می‌رسد.",
    "quota_exceeded": "سهمیهٔ کافی نداری؛ مصرفت را در «سهمیهٔ من» ببین.",
    "backend_unavailable": (
        "فعلاً به دانلودر دسترسی ندارم؛ کمی بعد دوباره امتحان کن."
    ),
    "direct_link_required": "فایلی پیدا نشد؛ لینک خود فایل یا پست را بفرست.",
    "too_large": "حجم فایل از سقف ۵۰ مگابایت بیشتر است؛ فایل ارسال نشد.",
    "source_unavailable": "فایل حذف شده یا منبع اجازهٔ دریافت آن را نمی‌دهد.",
    "login_required": (
        "این محتوا به ورود به حساب نیاز دارد و فعلاً قابل دریافت نیست."
    ),
    "collection_unsupported": (
        "این مجموعه بیش از ۵۰ فایل دارد؛ لینک کوچک‌تری بفرست."
    ),
    "spotify_unavailable": (
        "برای Spotify لینک یک آهنگ بفرست؛ آلبوم و "
        "پلی‌لیست هنوز پشتیبانی نمی‌شوند."
    ),
    "matching_track_unavailable": (
        "نسخهٔ کامل و مطابق این آهنگ در منابع دیگر پیدا نشد."
    ),
    "source_engine_unavailable": (
        "مسیر دریافت این منبع فعلاً در دسترس نیست؛ کمی بعد امتحان کن."
    ),
    "source_auth_unavailable": "اتصال حساب این منبع فعلاً در دسترس نیست.",
    "unsupported_source": (
        "هنوز نمی‌توانم از این لینک دانلود کنم؛ راهنما را ببین."
    ),
    "transfer_failed": "دانلود کامل نشد؛ کمی بعد دوباره لینک را بفرست.",
    "incomplete_file": "فایل کامل دریافت نشد؛ نسخهٔ ناقص را ارسال نکردم.",
    "too_many_redirects": "این لینک به فایل نمی‌رسد؛ لینک اصلی را بفرست.",
    "cancelled": "دانلود لغو شد؛ می‌توانی لینک تازه‌ای بفرستی.",
    "collection_delivery_failed": (
        "ارسال مجموعه کامل نشد؛ فایل‌های ارسال‌شده در چت هستند."
    ),
    "collection_delivery_unknown": (
        "تأیید ارسال یک فایل نرسید؛ چت را بررسی کن. "
        "ادامهٔ مجموعه متوقف شد تا فایل تکراری نفرستیم."
    ),
    "delivery_failed": "فایل دریافت شد، اما ارسال آن در تلگرام انجام نشد.",
    "delivery_unknown": (
        "تأیید ارسال را دریافت نکردم. ممکن است فایل به چت رسیده باشد؛ "
        "چت را بررسی کن. برای جلوگیری از تکرار، فایل دوباره ارسال نمی‌شود."
    ),
    "not_found": "این دانلود پیدا نشد؛ فهرست «دانلودهای من» را ببین.",
    "cannot_cancel": "این دانلود دیگر قابل لغو نیست؛ وضعیتش را بررسی کن.",
    "idempotency_conflict": "لینک جدید را در یک پیام تازه بفرست.",
}

STATUSES = {
    "accepted": "🔎 بررسی لینک",
    "planning": "🔎 بررسی لینک",
    "queued": "⏳ در صف دانلود",
    "downloading": "⬇️ در حال دانلود",
    "delivering": "📤 در حال ارسال",
    "completed": "✅ فایل ارسال شد",
    "partial": "📦 ارسال بخشی از فایل‌ها",
    "delivery_unknown": "🔍 ارسال نیاز به بررسی دارد",
    "failed": "⚠️ دانلود انجام نشد",
    "cancelled": "✋ دانلود لغو شد",
}

HOME_BUTTONS = (
    (Button("🔗 دانلود جدید", "menu:new", "primary"),),
    (
        Button("📂 دانلودهای من", "menu:jobs"),
        Button("💎 سهمیهٔ من", "menu:usage"),
    ),
    (
        Button("💡 راهنما", "menu:help"),
        Button("🦋 دربارهٔ پاپیلیو", "menu:about"),
    ),
)
BACK_HOME = (Button("🦋 خانه", "menu:home"),)


def digits(value) -> str:
    return str(value).translate(str.maketrans("0123456789", "۰۱۲۳۴۵۶۷۸۹"))


def size_text(value: int) -> str:
    if value >= 1_000_000_000:
        return digits(f"{value / 1_000_000_000:.2f}") + " گیگابایت"
    return digits(f"{value / 1_000_000:.1f}") + " مگابایت"


def error_text(code: str) -> str:
    prefix = "🔍 " if code == "delivery_unknown" else "⚠️ "
    return prefix + ERRORS.get(
        code, "درخواست انجام نشد؛ کمی بعد دوباره امتحان کن."
    )


def error_screen(code: str) -> Screen:
    return Screen(
        "<b>بیایید دوباره بررسی کنیم</b>\n\n" + escape(error_text(code)),
        HOME_BUTTONS,
    )


def home_screen() -> Screen:
    return Screen(
        "🦋 <b>پاپیلیو | Papilio</b>\n"
        "لینک بده، فایل بگیر ✨\n\n"
        "🎬 ویدیو با فرمت <b>MP4</b>\n"
        "🎧 موسیقی با فرمت <b>MP3</b>\n"
        "📂 چند فایل؟ جدا و به ترتیب\n\n"
        "<blockquote>لینکت را همین‌جا بفرست؛ پیشرفت "
        "دانلود را در همان کارت ببین.</blockquote>\n"
        "<i>یک لینک در هر پیام · تا ۵۰ مگابایت</i>",
        HOME_BUTTONS,
        "welcome",
    )


def new_download_screen() -> Screen:
    return Screen(
        "🔗 <b>لینک آماده است؟</b>\n\n"
        "لینک ویدیو، آهنگ یا پست را همین‌جا بفرست.\n"
        "من وضعیت دریافت را در یک کارت جدا نشان می‌دهم.\n\n"
        "<blockquote>هر پیام یک لینک عمومی\nهر فایل یا "
        "بسته تا ۵۰ مگابایت</blockquote>",
        (BACK_HOME,),
        "download",
    )


def about_screen() -> Screen:
    return Screen(
        "🦋 <b>با پاپیلیو آشنا شو</b>\n"
        "یک پروانه، برای جمع‌کردن چیزهایی که دوست داری ✨\n\n"
        "🎬 ویدیوهایت را با MP4 بگیر.\n"
        "🎧 آهنگ‌هایت را با MP3 گوش کن.\n"
        "📂 دانلودها و سهمیه‌ات همیشه در دسترس‌اند.\n\n"
        "<blockquote>Instagram · SoundCloud · لینک مستقیم\n"
        "YouTube بسته به دسترسی منبع\n"
        "Spotify با نسخهٔ مرتبط و نمایش منبع</blockquote>\n"
        "<i>فقط فایل کامل؛ بدون کوتاه‌کردن برای جا شدن در سقف حجم.</i>",
        (
            (Button("✨ پروانهٔ متحرک", "menu:mascot"),),
            (
                Button("🔗 دانلود جدید", "menu:new", "primary"),
                Button("🦋 خانه", "menu:home"),
            ),
        ),
        "welcome",
    )


def help_screen() -> Screen:
    return Screen(
        "💡 <b>سه قدم تا فایل</b>\n\n"
        "<b>۱.</b> یک لینک عمومی بفرست.\n"
        "<b>۲.</b> درصد کل دانلود را در کارت ببین.\n"
        "<b>۳.</b> فایل کامل را در همین چت بگیر ✨\n\n"
        "🎬 ویدیو → <b>MP4</b>   🎧 آهنگ → <b>MP3</b>\n"
        "📂 مجموعه → <b>فایل‌های جدا، به ترتیب</b>\n\n"
        "<b>قبل از شروع</b>\n"
        "• سقف هر فایل یا بسته: ۵۰ مگابایت\n"
        "• هر مجموعه: حداکثر ۵۰ فایل\n"
        "• محتوای خصوصی یا نیازمند ورود ممکن است قابل دریافت نباشد.\n"
        "• Spotify: یک آهنگ، از منبع مرتبط با نام منبع.\n\n"
        "<blockquote>اگر حجم کل معلوم نباشد، به‌جای درصد "
        "ساختگی، حجم دریافت‌شده یا تعداد فایل‌های آماده را می‌بینی.</blockquote>",
        (
            (
                Button("🔗 دانلود جدید", "menu:new", "primary"),
                Button("🦋 خانه", "menu:home"),
            ),
        ),
        "download",
    )


def job_screen(job: JobView) -> Screen:
    active = job.status in {"queued", "downloading", "delivering"}
    title = (
        job.filename
        if job.filename != "download.dat"
        else job.progress.title or "دانلود شما"
    )
    if title == "download.dat":
        title = "دانلود شما"
    lines = [
        "🦋 <b>" + escape(title[:120]) + "</b>",
        STATUSES.get(job.status, "🔎 در حال بررسی"),
    ]
    progress = job.progress
    if job.cancel_requested and job.status == "downloading":
        lines += ["", "✋ درخواست لغو ثبت شد؛ دریافت در حال توقف است."]
    if job.status in {
        "downloading",
        "delivering",
        "completed",
        "delivery_unknown",
    }:
        if progress.percent is not None:
            filled = progress.percent // 10
            lines += [
                "",
                "<code>"
                + "▰" * filled
                + "▱" * (10 - filled)
                + "</code>  <b>"
                + digits(progress.percent)
                + "٪</b>",
                "📦 پیشرفت فایل‌های مجموعه"
                if progress.basis == "items"
                else "🧩 پیشرفت بخش‌های فایل"
                if progress.basis == "parts"
                else "⬇️ پیشرفت کل دانلود",
            ]
        elif job.status == "downloading":
            lines += [
                "",
                "⏳ در حال دریافت؛ حجم کل هنوز مشخص نیست."
                if job.bytes
                else "🔎 آماده‌سازی لینک و پیدا کردن فایل…",
            ]
    if progress.total_items is not None and progress.total_items > 1:
        lines.append(
            "📦 "
            + digits(progress.completed_items)
            + " از "
            + digits(progress.total_items)
            + " فایل آماده"
        )
    if (
        (progress.total_items or 0) > 1
        and (job.sent_items or job.status != "completed")
        and job.status
        in {"delivering", "completed", "partial", "delivery_unknown"}
    ):
        lines.append(
            "📤 "
            + digits(job.sent_items)
            + " از "
            + digits(progress.total_items)
            + " فایل ارسال شد"
        )
    if job.bytes:
        lines.append("💾 دریافت‌شده: <b>" + size_text(job.bytes) + "</b>")
    if job.status == "queued":
        lines += ["", "لینک ثبت شد؛ دانلود با رسیدن نوبت شروع می‌شود."]
    if job.status == "delivering":
        lines += ["", "✨ دریافت کامل شد؛ فایل در راه همین چت است."]
    if job.error:
        lines += ["", escape(error_text(job.error))]
    if job.status == "completed":
        lines += ["", "فایل کامل در همین چت است؛ از آن لذت ببر 💜"]
    if job.source_url is not None:
        lines += [
            "",
            '🔗 <a href="'
            + escape(job.source_url, quote=True)
            + '">منبع نسخهٔ مرتبط</a>',
        ]
    buttons = []
    if active:
        buttons.append((Button("↻ بررسی وضعیت", f"job:{job.id}"),))
    if job.status in {"queued", "downloading"} and not job.cancel_requested:
        buttons.append(
            (Button("✋ لغو دانلود", f"cancel:{job.id}", "danger"),)
        )
    buttons.append(
        (
            Button("🔗 دانلود جدید", "menu:new", "primary"),
            Button("📂 دانلودهای من", "menu:jobs"),
        )
    )
    buttons.append(BACK_HOME)
    return Screen("\n".join(lines), tuple(buttons))


def history_screen(page: JobPage) -> Screen:
    heading = "📂 <b>دانلودهای من</b>"
    if page.items:
        text = (
            heading
            + "\n<i>صفحهٔ "
            + digits(page.offset // 10 + 1)
            + "</i>\n\nبرای دیدن جزئیات، یک دانلود را انتخاب کن."
        )
    else:
        text = (
            heading + "\n\nاینجا جای فایل‌هایی است که دوست داری "
            "✨\nهنوز دانلودی در این صفحه نیست؛ اولین لینک را بفرست."
        )
    rows = tuple(
        (
            Button(
                digits(page.offset + index)
                + " · "
                + (
                    job.progress.title
                    or (
                        job.filename
                        if job.filename != "download.dat"
                        else "دانلود"
                    )
                )[:28]
                + " · "
                + STATUSES.get(job.status, "🔎 بررسی")
                + (
                    " · " + digits(job.progress.percent) + "٪"
                    if job.progress.percent is not None
                    and job.status == "downloading"
                    else ""
                ),
                f"job:{job.id}",
            ),
        )
        for index, job in enumerate(page.items, 1)
    )
    navigation = ()
    if page.offset:
        navigation += (
            Button("‹ قبلی", f"history:{max(0, page.offset - 10)}"),
        )
    if page.has_more:
        navigation += (Button("بعدی ›", f"history:{page.offset + 10}"),)
    if navigation:
        rows += (navigation,)
    rows += (
        (
            Button("🔗 دانلود جدید", "menu:new", "primary"),
            Button("↻ تازه‌سازی", f"history:{page.offset}"),
        ),
        BACK_HOME,
    )
    return Screen(text, rows, "complete")


def usage_screen(quota: dict[str, int]) -> Screen:
    limit = quota["limit_bytes"]
    consumed, reserved = quota["consumed"], quota["reserved"]
    remaining = max(0, limit - consumed - reserved)
    percent = min(100, (consumed * 100 // limit)) if limit else 0
    filled = percent // 10
    bar = "▰" * filled + "▱" * (10 - filled)
    hint = (
        "هنوز جا برای فایل‌های تازه داری 💜"
        if remaining
        else "سهمیهٔ قابل استفاده تمام شده است."
    )
    return Screen(
        "💎 <b>سهمیهٔ من</b>\n"
        "<i>پلن رایگان · دورهٔ ۳۰ روزه</i>\n\n"
        "<b>" + size_text(remaining) + "</b>\n"
        "سهمیهٔ باقی‌مانده ✨\n\n"
        "<code>" + bar + "</code>  <b>" + digits(percent) + "٪ مصرف‌شده</b>\n\n"
        "<blockquote>🎧 مصرف قطعی: " + size_text(consumed) + "\n"
        "⏳ برای دانلودهای جاری: " + size_text(reserved) + "\n"
        "🎁 کل سهمیه: " + size_text(limit) + "</blockquote>\n" + hint + "\n\n"
        "<i>سهمیهٔ دانلود جاری موقتاً کنار گذاشته "
        "می‌شود؛ مصرف با تأیید ارسال ثبت می‌شود.</i>",
        (
            (
                Button("🔗 دانلود جدید", "menu:new", "primary"),
                Button("↻ تازه‌سازی سهمیه", "menu:usage"),
            ),
            BACK_HOME,
        ),
        "complete",
    )
