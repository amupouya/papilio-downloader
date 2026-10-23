from downloader_bot.domain.screens import Button, Screen
from downloader_bot.presentation import BACK_HOME, digits
from downloader_contracts.preferences import MediaMode, PreferenceView


def preferences_screen(value: PreferenceView) -> Screen:
    modes = (
        (MediaMode.AUTO, "خودکار"),
        (MediaMode.AUDIO, "🎵 صدا"),
        (MediaMode.VIDEO, "🎬 ویدیو"),
    )
    mode_buttons = tuple(
        Button(
            ("✓ " if value.mode == mode else "") + label,
            f"pref:mode:{mode.value}",
        )
        for mode, label in modes
    )
    quality_buttons = tuple(
        Button(
            ("✓ " if value.max_height == height else "")
            + ("خودکار" if height is None else digits(height) + "p"),
            f"pref:quality:{height or 'auto'}",
        )
        for height in (None, 360, 480, 720, 1080)
    )
    return Screen(
        "⚙️ <b>تنظیمات دانلود</b>\n\n"
        "<b>نوع دریافت</b>\n"
        "انتخاب پیش‌فرضت را برای آهنگ و ویدیو ذخیره کن.\n\n"
        "<b>سقف کیفیت ویدیو</b>\n"
        "کیفیت موجود تا سقف انتخابت؛ با رعایت محدودیت حجم.\n\n"
        "✨ تغییرها ذخیره می‌شوند؛ پس از فرستادن لینک، "
        "«پیش‌فرض من» را بزن یا کیفیت دیگری انتخاب کن.",
        (mode_buttons, quality_buttons[:3], quality_buttons[3:], BACK_HOME),
        "header",
    )
