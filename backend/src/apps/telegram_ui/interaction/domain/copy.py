from enum import StrEnum


class CopyKey(StrEnum):
    HELP_HEADING = "help_heading"
    SEARCH_HEADING = "search_heading"
    SEARCH_MENU = "search_menu"
    SEARCH_PROMPT = "search_prompt"
    SEARCH_PLACEHOLDER = "search_placeholder"
    SEARCH_RESULTS = "search_results"
    SEARCH_INVALID = "search_invalid"
    SEARCH_EMPTY = "search_empty"
    SEARCH_UNAVAILABLE = "search_unavailable"
    START_REQUIRED = "start_required"
    LINKS_INVALID = "links_invalid"
    REQUEST_EMPTY = "request_empty"
    REQUEST_HEADING = "request_heading"
    REQUEST_ACCEPTED = "request_accepted"
    REQUEST_SKIPPED = "request_skipped"
    REQUEST_UNAVAILABLE = "request_unavailable"
    DOWNLOAD_FORMAT_PROMPT = "download_format_prompt"
    DOWNLOAD_FORMAT_CHECKING = "download_format_checking"
    DOWNLOAD_FORMAT_UNDISCLOSED = "download_format_undisclosed"
    DOWNLOAD_FORMAT_UNAVAILABLE = "download_format_unavailable"
    DOWNLOAD_DEFAULT_PROMPT = "download_default_prompt"
    DOWNLOAD_DEFAULT_SAVED = "download_default_saved"
    TRACKING = "tracking"
    RESULT_UNAVAILABLE = "result_unavailable"
    MEMBERSHIP_REQUIRED = "membership_required"
    MEMBERSHIP_UNAVAILABLE = "membership_unavailable"
    MEMBERSHIP_CONFIRMED = "membership_confirmed"
    STATUS_WAITING = "status_waiting"
    STATUS_PREPARING = "status_preparing"
    STATUS_DOWNLOADING = "status_downloading"
    STATUS_CONVERTING = "status_converting"
    STATUS_UPLOADING = "status_uploading"
    STATUS_TRANSFERRED = "status_transferred"
    STATUS_DOWNLOAD_BYTES = "status_download_bytes"
    STATUS_UPLOAD_BYTES = "status_upload_bytes"
    STATUS_ETA = "status_eta"
    STATUS_SENT_FILES = "status_sent_files"
    STATUS_SENDING = "status_sending"
    STATUS_SENT = "status_sent"
    STATUS_PARTIAL = "status_partial"
    STATUS_EMPTY = "status_empty"
    STATUS_FAILED = "status_failed"
    STATUS_UNKNOWN = "status_unknown"
    STATUS_PROGRESS = "status_progress"
    INLINE_LINK = "inline_link"


class CopyText:
    defaults = {
        CopyKey.HELP_HEADING: "راهنما",
        CopyKey.SEARCH_HEADING: "جست‌وجوی رسانه",
        CopyKey.SEARCH_MENU: "از کدام منبع شروع کنیم؟",
        CopyKey.SEARCH_PROMPT: "عبارت جست‌وجو را در پاسخ به همین پیام بفرست.",
        CopyKey.SEARCH_PLACEHOLDER: "عبارت جست‌وجو…",
        CopyKey.SEARCH_RESULTS: "نتایج {source}",
        CopyKey.SEARCH_INVALID: "عبارت جست‌وجو باید بین ۱ تا ۲۰۰ نویسه باشد.",
        CopyKey.SEARCH_EMPTY: (
            "نتیجه‌ای پیدا نشد. یک عبارت یا منبع دیگر را امتحان کن."
        ),
        CopyKey.SEARCH_UNAVAILABLE: "جست‌وجو در این منبع فعلاً در دسترس نیست.",
        CopyKey.START_REQUIRED: (
            "برای شروع یک‌بار /start را بزن، بعد لینک را بفرست."
        ),
        CopyKey.LINKS_INVALID: (
            "لینک‌ها قابل خواندن نبودند. دوباره با لینک‌های کمتری بفرست."
        ),
        CopyKey.REQUEST_EMPTY: (
            "لینک قابل دانلودی پیدا نشد. "
            "یک لینک رسانه بفرست یا «جست‌وجو» را انتخاب کن."
        ),
        CopyKey.REQUEST_HEADING: "درخواست ثبت شد",
        CopyKey.REQUEST_ACCEPTED: "{count} لینک در صف آماده‌سازی است.",
        CopyKey.REQUEST_SKIPPED: "{count} لینک قابل دریافت نبود.",
        CopyKey.REQUEST_UNAVAILABLE: "این درخواست در دسترس نیست.",
        CopyKey.DOWNLOAD_FORMAT_PROMPT: "کیفیت یا نوع فایل را انتخاب کن.",
        CopyKey.DOWNLOAD_FORMAT_CHECKING: (
            "دارم کیفیت و صدای منبع را بررسی می‌کنم…"
        ),
        CopyKey.DOWNLOAD_FORMAT_UNDISCLOSED: (
            "این لینک کیفیت جداگانه‌ای برای انتخاب نشان نمی‌دهد."
        ),
        CopyKey.DOWNLOAD_FORMAT_UNAVAILABLE: (
            "بررسی کیفیت منبع انجام نشد. می‌توانی فایل اصلی را درخواست کنی."
        ),
        CopyKey.DOWNLOAD_DEFAULT_PROMPT: (
            "فرمت پیش‌فرض برای دانلودهای بعدی را انتخاب کن."
        ),
        CopyKey.DOWNLOAD_DEFAULT_SAVED: "پیش‌فرض دانلود ذخیره شد.",
        CopyKey.TRACKING: "کد پیگیری",
        CopyKey.RESULT_UNAVAILABLE: "این نتیجه در دسترس نیست.",
        CopyKey.MEMBERSHIP_REQUIRED: (
            "برای دانلود، عضو کانال‌های زیر شو و عضویتت را دوباره بررسی کن."
        ),
        CopyKey.MEMBERSHIP_UNAVAILABLE: (
            "فعلاً نتوانستم عضویت را از تلگرام تأیید کنم. "
            "کمی بعد دوباره امتحان کن."
        ),
        CopyKey.MEMBERSHIP_CONFIRMED: (
            "عضویت تأیید شد. لینک را دوباره بفرست "
            "یا نتیجهٔ جست‌وجو را انتخاب کن."
        ),
        CopyKey.STATUS_WAITING: "در صف دانلود",
        CopyKey.STATUS_PREPARING: "در حال آماده‌سازی فایل از منبع",
        CopyKey.STATUS_DOWNLOADING: "در حال دانلود فایل {position}",
        CopyKey.STATUS_CONVERTING: "در حال تبدیل فایل {position}",
        CopyKey.STATUS_UPLOADING: "در حال ذخیرهٔ فایل {position}",
        CopyKey.STATUS_TRANSFERRED: "در حال نهایی‌کردن فایل {position}",
        CopyKey.STATUS_DOWNLOAD_BYTES: "دریافت از منبع · {size}",
        CopyKey.STATUS_UPLOAD_BYTES: "انتقال به فضای ذخیره‌سازی · {size}",
        CopyKey.STATUS_ETA: "زمان تقریبی باقی‌مانده · {seconds} ثانیه",
        CopyKey.STATUS_SENT_FILES: "{count} فایل به این گفت‌وگو ارسال شد.",
        CopyKey.STATUS_SENDING: "در حال ارسال به چت",
        CopyKey.STATUS_SENT: "ارسال شد",
        CopyKey.STATUS_PARTIAL: "بخشی از فایل‌ها ارسال شدند",
        CopyKey.STATUS_EMPTY: "درخواست قابل دانلودی ثبت نشد",
        CopyKey.STATUS_FAILED: "فایلی ارسال نشد",
        CopyKey.STATUS_UNKNOWN: "نتیجهٔ ارسال هنوز قطعی نیست",
        CopyKey.STATUS_PROGRESS: "{ready} از {total} لینک آماده",
        CopyKey.INLINE_LINK: "لینک رسانه",
    }
