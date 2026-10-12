from html import escape

from downloader_bot.domain.screens import Button, Screen
from downloader_contracts.api import DeliveryRequest, JobPage, JobView

COMPLETE_CAPTION = "فایل کامل · پاپیلیو 🦋"


def delivery_caption(request: DeliveryRequest) -> str:
    if request.source_url is not None:
        return (
            COMPLETE_CAPTION
            + "\nنسخهٔ مرتبط با لینک Spotify"
            + "\nمنبع فایل: "
            + request.source_url
        )
    return COMPLETE_CAPTION


ERRORS = {
    "single_link_required": "در هر پیام یک لینک بفرست.",
    "storage_full": "فضای دانلود پر است. کمی بعد دوباره بفرست.",
    "unsafe_url": "این آدرس قابل دریافت نیست. لینک عمومی بفرست.",
    "busy": "چند دانلود در جریان است. کمی بعد دوباره لینک را بفرست.",
    "quota_exceeded": "سهمیه کافی نداری. مصرفت را با /usage ببین.",
    "backend_unavailable": (
        "فعلاً نمی‌توانم دانلود را شروع کنم. کمی بعد دوباره امتحان کن."
    ),
    "direct_link_required": ("فایل پیدا نشد. لینک خود فایل یا پست را بفرست."),
    "too_large": "حجم فایل بیشتر از سقف فعلی ۲۰ مگابایت است. فایل ارسال نشد.",
    "source_unavailable": "فایل حذف شده یا منبع اجازهٔ دریافت آن را نمی‌دهد.",
    "login_required": "این محتوا بدون ورود به حساب قابل دریافت نیست.",
    "collection_unsupported": "بیش از ۵۰ فایل است. لینک کوچک‌تری بفرست.",
    "spotify_unavailable": "فعلاً لینک مستقیم یک آهنگ Spotify را بفرست.",
    "matching_track_unavailable": (
        "نسخهٔ کامل و مطابق این آهنگ در منابع دیگر پیدا نشد."
    ),
    "source_auth_unavailable": "نشست دریافت از این منبع فعلاً در دسترس نیست.",
    "unsupported_source": "هنوز نمی‌توانم از این لینک دانلود کنم.",
    "transfer_failed": ("دانلود کامل نشد. کمی بعد دوباره لینک را بفرست."),
    "incomplete_file": "فایل کامل دریافت نشد؛ نسخهٔ ناقص را ارسال نکردم.",
    "too_many_redirects": "این لینک به فایل نمی‌رسد. لینک اصلی را بفرست.",
    "cancelled": "دانلود لغو شد.",
    "delivery_failed": "فایل دریافت شد، اما ارسال آن در تلگرام انجام نشد.",
    "delivery_unknown": (
        "تأیید ارسال را دریافت نکردم. ممکن است فایل به چت رسیده باشد؛ "
        "برای جلوگیری از ارسال تکراری، دوباره ارسالش نمی‌کنم."
    ),
    "not_found": "این دانلود پیدا نشد. فهرست دانلودها را با /jobs ببین.",
    "cannot_cancel": "این دانلود دیگر قابل لغو نیست. وضعیتش را با /jobs ببین.",
    "idempotency_conflict": "لینک جدید را در یک پیام تازه بفرست.",
}


STATUSES = {
    "accepted": "بررسی لینک",
    "planning": "بررسی لینک",
    "queued": "در صف دریافت",
    "downloading": "در حال دریافت",
    "delivering": "در حال ارسال فایل",
    "completed": "فایل ارسال شد",
    "partial": "ارسال بخشی از فایل‌ها",
    "delivery_unknown": "ارسال نیاز به بررسی دارد",
    "failed": "دانلود انجام نشد",
    "cancelled": "دانلود لغو شد",
}

HOME_BUTTONS = (
    (Button("ارسال لینک جدید", "menu:new", "primary"),),
    (Button("دانلودهای من", "menu:jobs"), Button("سهمیهٔ من", "menu:usage")),
    (Button("راهنما و محدودیت‌ها", "menu:help"),),
)


def digits(value) -> str:
    return str(value).translate(str.maketrans("0123456789", "۰۱۲۳۴۵۶۷۸۹"))


def size_text(value: int) -> str:
    if value >= 1_000_000_000:
        return digits(f"{value / 1_000_000_000:.2f}") + " گیگابایت"
    return digits(f"{value / 1_000_000:.1f}") + " مگابایت"


def error_text(code: str) -> str:
    return ERRORS.get(code, "درخواست انجام نشد. کمی بعد دوباره امتحان کن.")


def home_screen() -> Screen:
    return Screen(
        "<b>پاپیلیو</b> 🦋\n"
        "ویدیو، موسیقی و فایل؛ از لینک تا دریافت.\n\n"
        "لینکت را همین‌جا بفرست. وضعیت دریافت را در همان پیام می‌بینی.\n\n"
        "<blockquote>هر پیام یک لینک · هر فایل تا ۲۰ مگابایت</blockquote>",
        HOME_BUTTONS,
    )


def help_screen() -> Screen:
    return Screen(
        "<b>از لینک تا فایل</b>\n\n"
        "۱ · یک لینک عمومی بفرست.\n"
        "۲ · پیشرفت دریافت و تعداد فایل‌ها را ببین.\n"
        "۳ · فایل کامل را در همین چت دریافت کن.\n\n"
        "<b>مجموعه‌ها</b>\n"
        "درصد، پیشرفت کل مجموعه است. وقتی اندازه‌ها مشخص نباشند، "
        "پیشرفت با تعداد فایل‌های آماده نمایش داده می‌شود.\n\n"
        "<b>محدودیت فعلی</b>\n"
        "۲۰ مگابایت برای فایل یا بستهٔ کامل · حداکثر ۵۰ فایل در مجموعه.\n"
        "محتوای خصوصی یا محدودشده ممکن است قابل دریافت نباشد.",
        (
            (
                Button("ارسال لینک", "menu:new", "primary"),
                Button("دانلودهای من", "menu:jobs"),
            ),
        ),
    )


def job_screen(job: JobView) -> Screen:
    active = job.status in {"queued", "downloading", "delivering"}
    title = (
        "درخواست دانلود"
        if job.filename == "download.dat"
        else escape(job.filename)
    )
    lines = [f"<b>{title}</b>", STATUSES.get(job.status, "در حال بررسی")]
    progress = job.progress
    if job.cancel_requested and job.status == "downloading":
        lines.append("درخواست لغو ثبت شده؛ دریافت متوقف می‌شود.")
    if job.status == "downloading":
        if progress.percent is not None:
            filled = progress.percent // 10
            lines += [
                "",
                "<code>" + "█" * filled + "░" * (10 - filled) + "</code>",
                "<b>"
                + digits(progress.percent)
                + "٪</b> · "
                + (
                    "پیشرفت فایل‌های مجموعه"
                    if progress.basis == "items"
                    else "پیشرفت کل دریافت"
                ),
            ]
        else:
            lines += ["", "حجم کل هنوز مشخص نیست؛ دریافت در جریان است."]
    if progress.total_items is not None and progress.total_items > 1:
        lines.append(
            digits(progress.completed_items)
            + " از "
            + digits(progress.total_items)
            + " فایل آماده"
        )
    if job.bytes:
        lines.append("دریافت‌شده: " + size_text(job.bytes))
    if job.status == "delivering":
        lines += ["", "دریافت کامل شد. فایل در حال ارسال به همین چت است."]
    if job.error:
        lines += ["", escape(error_text(job.error))]
    if job.status == "completed":
        lines += ["", "فایل کامل را در همین چت دریافت کردی."]
    if job.source_url is not None:
        lines += ["", "منبع نسخهٔ مرتبط: " + escape(job.source_url)]
    buttons = []
    if job.status in {"queued", "downloading"} and not job.cancel_requested:
        buttons.append((Button("لغو دریافت", f"cancel:{job.id}", "danger"),))
    if active:
        buttons.append((Button("تازه‌سازی وضعیت", f"job:{job.id}"),))
    buttons.append(
        (
            Button("دانلود جدید", "menu:new", "primary"),
            Button("دانلودهای من", "menu:jobs"),
        )
    )
    return Screen("\n".join(lines), tuple(buttons))


def history_screen(page: JobPage) -> Screen:
    text = (
        "<b>دانلودهای من</b>\n"
        "برای دیدن وضعیت و کنترل دریافت، یک مورد را انتخاب کن."
    )
    if not page.items:
        text = "<b>دانلودهای من</b>\nهنوز دانلودی در این صفحه نیست."
    rows = tuple(
        (
            Button(
                digits(page.offset + index)
                + " · "
                + STATUSES.get(job.status, "در حال بررسی")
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
            Button("صفحهٔ قبل", f"history:{max(0, page.offset - 10)}"),
        )
    if page.has_more:
        navigation += (Button("صفحهٔ بعد", f"history:{page.offset + 10}"),)
    if navigation:
        rows += (navigation,)
    rows += (
        (
            Button("دانلود جدید", "menu:new", "primary"),
            Button("خانه", "menu:home"),
        ),
    )
    return Screen(text, rows)


def usage_screen(quota: dict[str, int]) -> Screen:
    remaining = max(
        0, quota["limit_bytes"] - quota["consumed"] - quota["reserved"]
    )
    return Screen(
        "<b>سهمیهٔ من</b>\n\n"
        "قابل استفاده: <b>" + size_text(remaining) + "</b>\n"
        "مصرف‌شده: " + size_text(quota["consumed"]) + "\n"
        "رزرو دانلودهای جاری: " + size_text(quota["reserved"]) + "\n\n"
        "سهمیهٔ هر دوره: " + size_text(quota["limit_bytes"]) + " در ۳۰ روز.\n"
        "مصرف پس از تأیید ارسال فایل ثبت می‌شود.",
        (
            (
                Button("دانلود جدید", "menu:new", "primary"),
                Button("خانه", "menu:home"),
            ),
        ),
    )
