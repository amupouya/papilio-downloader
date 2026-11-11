from html import escape

from downloader_bot.domain.screens import Button, Screen
from downloader_bot.presentation_media import caption_facts
from downloader_contracts.access import DOWNLOAD_CHANNEL
from downloader_contracts.api import (
    DeliveryRequest,
    JobPage,
    JobView,
    SourceReport,
)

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
    if request.media is not None:
        prefix += "\n\n" + caption_facts(request.media)
    return prefix


ERRORS = {
    "membership_unavailable": (
        "بررسی عضویت فعلاً پاسخ نداد؛ کمی بعد دوباره بررسی کن. "
        "هنوز دانلودی ثبت نشده است."
    ),
    "recognition_disabled": (
        "شناسایی از صدا هنوز روی این سرور فعال نیست. "
        "برای دانلود، لینک آهنگ یا ویدیو را بفرست."
    ),
    "recognition_sample_too_large": (
        "برای شناسایی، یک تکهٔ کوتاه‌تر از صدا یا ویدیو بفرست."
    ),
    "recognition_busy": (
        "یک جست‌وجوی آهنگ در حال انجام داری؛ نتیجه‌اش که رسید دوباره بفرست."
    ),
    "recognition_unavailable": (
        "شناسایی آهنگ فعلاً انجام نشد؛ کمی بعد دوباره امتحان کن."
    ),
    "playlist_media_required": (
        "پلی‌لیست شخصی برای آهنگ و ویدیو است؛ "
        "لینک عکس یا فایل دیگر را جدا بفرست."
    ),
    "playlist_not_found": "این پلی‌لیست پیدا نشد؛ «پلی‌لیست‌های من» را باز کن.",
    "playlist_changed": (
        "پلی‌لیست تغییر کرده؛ دوباره بازش کن تا ترتیب تازه را ببینی."
    ),
    "playlist_no_new_members": "همهٔ اعضای این پلی‌لیست قبلاً دریافت شده‌اند.",
    "playlist_retry_not_available": (
        "برای این درخواست عضو ناموفقِ قابل‌تلاش پیدا نشد."
    ),
    "playlist_add_forbidden": "مالک این پلی‌لیست اجازهٔ افزودن عضو نداده است.",
    "playlist_empty": "اول لینک آهنگ یا ویدیو را به پلی‌لیستت اضافه کن.",
    "playlist_full": "هر پلی‌لیست تا ۵۰ لینک جا دارد؛ یک پلی‌لیست تازه بساز.",
    "playlist_limit": "۲۰ پلی‌لیست داری؛ برای ساخت تازه، یکی را حذف کن.",
    "invalid_playlist_title": "اسم پلی‌لیست باید بین ۱ تا ۸۰ کاراکتر باشد.",
    "playlist_links_required": (
        "لینک هر آهنگ یا ویدیو را در یک خط جدا بفرست؛ تا ۵۰ لینک."
    ),
    "nested_playlist_unsupported": (
        "در پلی‌لیست شخصی، لینک تکی آهنگ یا ویدیو اضافه کن؛ "
        "لینک آلبوم یا مجموعه را جدا بفرست."
    ),
    "single_link_required": "در هر پیام فقط یک لینک بفرست تا دانلودش کنم.",
    "storage_full": "فضای دریافت فعلاً پر است؛ کمی بعد دوباره لینک را بفرست.",
    "unsafe_url": "این آدرس قابل دریافت نیست. یک لینک عمومی بفرست.",
    "busy": (
        "ظرفیت دریافت فعلاً پر است؛ این درخواست ثبت نشد. "
        "کمی بعد دوباره امتحان کن."
    ),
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
        "لینک آهنگ، آلبوم یا پلی‌لیست عمومی Spotify را بفرست."
    ),
    "matching_track_unavailable": (
        "نسخهٔ کامل و مطابق این آهنگ در منابع دیگر پیدا نشد."
    ),
    "incomplete_catalogue": (
        "فهرست کامل آهنگ‌ها از منبع دریافت نشد؛ مجموعهٔ ناقص را ارسال نکردم."
    ),
    "source_engine_unavailable": (
        "مسیر دریافت این منبع فعلاً در دسترس نیست؛ کمی بعد امتحان کن."
    ),
    "storage_unavailable": (
        "ذخیرهٔ امن فایل در فضای ابری انجام نشد؛ کمی بعد دوباره تلاش کن."
    ),
    "storage_integrity_conflict": (
        "بررسی سلامت فایل ذخیره‌شده ناموفق بود؛ فایل را ارسال نکردم."
    ),
    "source_auth_unavailable": "اتصال حساب این منبع فعلاً در دسترس نیست.",
    "unsupported_source": (
        "هنوز نمی‌توانم از این لینک دانلود کنم؛ راهنما را ببین."
    ),
    "transfer_failed": "دانلود کامل نشد؛ کمی بعد دوباره لینک را بفرست.",
    "incomplete_file": "فایل کامل دریافت نشد؛ نسخهٔ ناقص را ارسال نکردم.",
    "too_many_redirects": "این لینک به فایل نمی‌رسد؛ لینک اصلی را بفرست.",
    "cancelled": "دانلود لغو شد؛ می‌توانی لینک تازه‌ای بفرستی.",
    "collection_download_failed": (
        "بعضی آهنگ‌ها دریافت نشدند؛ فایل‌های موفق در همین چت ارسال شدند."
    ),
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
    "waiting_transfer": "⚡ آماده‌سازی مشترک فایل",
    "delivery_queued": "📤 آمادهٔ ارسال",
    "downloading": "⬇️ در حال دانلود",
    "delivering": "📤 در حال ارسال",
    "completed": "✅ فایل ارسال شد",
    "partial": "📦 ارسال بخشی از فایل‌ها",
    "delivery_unknown": "🔍 ارسال نیاز به بررسی دارد",
    "failed": "⚠️ دانلود انجام نشد",
    "cancelled": "✋ دانلود لغو شد",
}

HOME_BUTTONS = (
    (
        Button("🔎 جست‌وجو", "menu:search", "primary"),
        Button("🔗 دانلود لینک", "menu:new", "primary"),
    ),
    (
        Button("🎶 پلی‌لیست‌ها", "menu:playlists"),
        Button("📚 کتابخانه", "lib:open"),
    ),
    (
        Button("📂 دانلودهای من", "menu:jobs"),
        Button("⚙️ تنظیمات", "menu:settings"),
    ),
    (Button("💎 سهمیه", "menu:usage"), Button("📊 گزارش من", "menu:stats")),
    (Button("⭐ حمایت", "menu:support"), Button("💡 راهنما", "menu:help")),
    (Button("🦋 دربارهٔ پاپیلیو", "menu:about"),),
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
    if code in {"membership_required", "membership_unavailable"}:
        return Screen(
            (
                "🦋 <b>عضویت در کانال</b>\n\n"
                f"برای دانلود، اول عضو {DOWNLOAD_CHANNEL} شو؛ "
                "بعد «عضو شدم؛ بررسی کن» را بزن."
            )
            if code == "membership_required"
            else escape(error_text(code)),
            (
                (
                    Button(
                        "عضویت در کانال",
                        "",
                        url="https://t.me/" + DOWNLOAD_CHANNEL[1:],
                    ),
                ),
                (Button("عضو شدم؛ بررسی کن", "membership:check"),),
            ),
        )
    return Screen(
        "<b>بیایید دوباره بررسی کنیم</b>\n\n" + escape(error_text(code)),
        HOME_BUTTONS,
    )


def home_screen() -> Screen:
    return Screen(
        "🦋 <b>پاپیلیو</b>\n"
        "موسیقی و ویدیو، به سلیقهٔ تو.\n\n"
        "🔎 نامش رو می‌دونی؟ جست‌وجو کن.\n"
        "🔗 لینکش رو داری؟ همین‌جا بفرست.\n\n"
        "<blockquote>🎧 آهنگ MP3 · 🎬 ویدیو MP4\n"
        "کیفیت دلخواه · پلی‌لیست‌های شخصی</blockquote>",
        HOME_BUTTONS,
        "header",
    )


def new_download_screen() -> Screen:
    return Screen(
        "🔗 <b>لینکت را بفرست</b>\n\n"
        "یک لینک عمومی در هر پیام کافی است.\n"
        "پیشرفت دانلود را در کارت همان درخواست می‌بینی.\n\n"
        "<i>فایل‌های مجموعه، جدا و به ترتیب ارسال می‌شوند.</i>",
        (BACK_HOME,),
        "header",
    )


def about_screen() -> Screen:
    return Screen(
        "🦋 <b>پاپیلیو</b>\n\n"
        "آهنگ‌ها، ویدیوها و پست‌هایت، در همین چت.\n"
        "فایل کامل، با فرمت آمادهٔ پخش.\n\n"
        "<blockquote>YouTube · Instagram · X · Pinterest\n"
        "SoundCloud · Spotify · TikTok · RadioJavan</blockquote>\n"
        "🌐 لینک سایر صفحه‌های ویدیویی و فایل مستقیم را هم بفرست.\n"
        "<i>دسترسی هر لینک به شرایط منبع بستگی دارد.</i>",
        (
            (Button("✨ پروانهٔ متحرک", "menu:mascot"),),
            BACK_HOME,
        ),
        "header",
    )


def help_screen() -> Screen:
    return Screen(
        "💡 <b>از لینک تا فایل</b>\n\n"
        "۱. لینک عمومی را بفرست.\n"
        "۲. پیشرفت را در کارت دانلود دنبال کن.\n"
        "۳. فایل را در همین چت تحویل بگیر.\n\n"
        "🎧 آهنگ MP3  ·  🎬 ویدیو MP4\n"
        "📂 پلی‌لیست: فایل‌های جدا، به ترتیب\n\n"
        "<blockquote>هر فایل یا مجموعه تا ۵۰ مگابایت\n"
        "هر مجموعه تا ۵۰ فایل</blockquote>\n"
        "محتوای خصوصی یا نیازمند ورود ممکن است در دسترس نباشد.\n"
        "<i>تا وقتی اندازهٔ کل مشخص نباشد، حجم دریافت‌شده را می‌بینی.</i>",
        ((Button("🔗 دانلود جدید", "menu:new", "primary"),), BACK_HOME),
        "header",
    )


def source_report_screen(report: SourceReport) -> Screen:
    detail = (
        "هنوز فایلی تحویل نگرفته‌ای؛ اولین لینک را بفرست."
        if not report.total_files
        else "<b>" + digits(report.total_files) + " فایل</b> تحویل گرفته‌ای."
    )
    return Screen(
        "📊 <b>گزارش دانلودهای من</b>\n\n" + detail + "\n\n"
        "سهم هر منبع از تعداد فایل‌های ارسال‌شده، از شروع فعالیتت.\n"
        "<i>هر فایل پلی‌لیست جدا حساب می‌شود؛ فقط ارسال تأییدشده.</i>",
        ((Button("↻ تازه‌سازی گزارش", "menu:stats"),), BACK_HOME),
        report=report,
    )


def job_screen(job: JobView) -> Screen:
    active = job.status in {
        "planning",
        "queued",
        "downloading",
        "delivering",
        "waiting_transfer",
        "delivery_queued",
    }
    title = (
        job.filename
        if job.filename != "download.dat"
        else job.progress.title or "دانلود شما"
    )
    if title == "download.dat":
        title = "دانلود شما"
    lines = [
        "🦋 <b>" + escape(title[:120]) + "</b>",
        "🎵 دریافت و ارسال مجموعه"
        if job.status == "planning" and job.progress.total_items
        else STATUSES.get(job.status, "🔎 در حال بررسی"),
    ]
    if job.profile.value != "auto":
        label = (
            "🎵 MP3 · " + digits(job.profile.audio_kbps) + " kbps"
            if job.profile.audio_only
            else "🎬 MP4 · تا " + digits(job.profile.max_height) + "p"
        )
        lines.append(label)
    progress = job.progress
    if job.cancel_requested and job.status == "downloading":
        lines += ["", "✋ درخواست لغو ثبت شد؛ دریافت در حال توقف است."]
    if job.status in {
        "planning",
        "downloading",
        "delivery_queued",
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
        in {
            "planning",
            "delivering",
            "completed",
            "partial",
            "delivery_unknown",
        }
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
    if (
        job.status == "downloading"
        and progress.speed_bytes_per_second is not None
        and progress.speed_bytes_per_second > 0
    ):
        lines.append(
            "⚡ سرعت زنده: <b>"
            + size_text(progress.speed_bytes_per_second)
            + "/ث</b>"
        )
    if job.status == "queued":
        lines += ["", "لینک ثبت شد؛ دانلود با رسیدن نوبت شروع می‌شود."]
    if job.status == "delivering":
        lines += ["", "✨ دریافت کامل شد؛ فایل در راه همین چت است."]
    if job.error:
        lines += ["", escape(error_text(job.error))]
    if job.status == "completed":
        lines += ["", "فایل کامل در همین چت است؛ از آن لذت ببر 💜"]
    buttons = []
    if job.is_collection and job.status in {"failed", "partial"}:
        buttons.append(
            (
                Button(
                    "↻ تلاش دوبارهٔ اعضای ناموفق",
                    f"pl:retry:{job.id}",
                    "primary",
                ),
            )
        )
    if active:
        buttons.append((Button("↻ بررسی وضعیت", f"job:{job.id}"),))
    if (
        job.status
        in {
            "planning",
            "queued",
            "downloading",
            "waiting_transfer",
            "delivery_queued",
        }
        and not job.cancel_requested
    ):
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
    return Screen(text, rows, "header")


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
        "◉ <b>سهمیهٔ من</b>\n"
        "<i>رایگان · دورهٔ ۳۰ روزه</i>\n\n"
        "<b>" + size_text(remaining) + "</b> باقی‌مانده\n\n"
        "<code>" + bar + "</code>  <b>" + digits(percent) + "٪ مصرف‌شده</b>\n\n"
        "<blockquote>مصرف قطعی: " + size_text(consumed) + "\n"
        "دانلودهای جاری: " + size_text(reserved) + "\n"
        "کل سهمیه: " + size_text(limit) + "</blockquote>\n" + hint + "\n\n"
        "<i>مصرف پس از تأیید ارسال ثبت می‌شود.</i>",
        (
            (
                Button("🔗 دانلود جدید", "menu:new", "primary"),
                Button("↻ تازه‌سازی سهمیه", "menu:usage"),
            ),
            BACK_HOME,
        ),
        "header",
    )
