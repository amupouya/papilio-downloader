"""Local, bounded PNG reports. No user statistics leave the bot process."""

import asyncio
from io import BytesIO
from pathlib import Path

from aiogram.types import BufferedInputFile

from downloader_bot.presentation import digits
from downloader_contracts.api import SourceReport

ROOT = Path(__file__).parents[1] / "resources"
STYLES = {
    "youtube": ("YouTube", "#ff4545"),
    "instagram": ("Instagram", "#ef74bd"),
    "twitter": ("X", "#f1f2ff"),
    "pinterest": ("Pinterest", "#f14d6b"),
    "soundcloud": ("SoundCloud", "#ff9545"),
    "spotify": ("Spotify", "#45d889"),
    "tiktok": ("TikTok", "#65e4ee"),
    "radiojavan": ("RadioJavan", "#ad8bff"),
    "direct": ("لینک مستقیم", "#8390b7"),
    "other": ("سایر", "#8390b7"),
}
_render_slot = asyncio.Semaphore(1)


async def report_photo(report: SourceReport) -> BufferedInputFile:
    async with _render_slot:
        pending = asyncio.create_task(asyncio.to_thread(render_report, report))
        try:
            data = await asyncio.shield(pending)
        except asyncio.CancelledError:
            await pending
            raise
    return BufferedInputFile(data, filename="papilio-report.png")


def render_report(report: SourceReport) -> bytes:
    from PIL import Image, ImageDraw, ImageFont

    image = Image.new("RGB", (1200, 1360), "#101025")
    draw = ImageDraw.Draw(image)

    fonts = {}

    def font(size: int):
        if size not in fonts:
            fonts[size] = ImageFont.truetype(
                str(ROOT / "fonts/Vazirmatn.ttf"), size
            )
        return fonts[size]

    def rtl(x: int, y: int, text: str, size: int, color="#f5f3ff"):
        draw.text(
            (x, y),
            text,
            font=font(size),
            fill=color,
            anchor="ra",
            direction="rtl",
            language="fa",
        )

    draw.rounded_rectangle((40, 40, 1160, 270), radius=32, fill="#1c1a38")
    draw.text((85, 82), "PAPILIO", font=font(36), fill="#b5a3ff")
    rtl(1115, 83, "گزارش دانلودهای من", 48)
    rtl(1115, 165, "سهم هر منبع از فایل‌های تحویل‌شده", 29, "#afaecb")
    rtl(1115, 220, "از شروع فعالیت شما", 24, "#85849e")

    circle = (70, 450, 430, 810)
    draw.ellipse(circle, fill="#262440")
    start = -90.0
    if report.total_files:
        for row in report.sources:
            if not row.files:
                continue
            end = start + row.files * 360 / report.total_files
            draw.pieslice(
                circle, start=start, end=end, fill=STYLES[row.source][1]
            )
            start = end
    draw.ellipse((106, 486, 394, 774), fill="#101025")
    number = digits(f"{report.total_files:,}")
    draw.text(
        (250, 565),
        number,
        font=font(78 if len(number) < 6 else 50),
        fill="#ffffff",
        anchor="ma",
    )
    draw.text(
        (250, 675),
        "فایل",
        font=font(32),
        fill="#aaa9c4",
        direction="rtl",
        language="fa",
        anchor="ma",
    )
    rtl(430, 880, "فقط ارسال‌های تأییدشده", 25, "#b9b0db")
    rtl(430, 930, "هر فایل مجموعه، یک دانلود", 24, "#85849e")

    for index, row in enumerate(report.sources):
        y = 310 + index * 100
        title, color = STYLES[row.source]
        draw.rounded_rectangle(
            (500, y, 1160, y + 86), radius=20, fill="#1a1931"
        )
        draw.rounded_rectangle(
            (1082, y + 14, 1144, y + 74), radius=16, fill="#29263f"
        )
        logo = ROOT / "logos" / (row.source + ".png")
        if logo.is_file():
            with Image.open(logo) as opened:
                mark = opened.convert("RGBA")
                mark.thumbnail((40, 40))
                image.paste(
                    mark,
                    (1113 - mark.width // 2, y + 44 - mark.height // 2),
                    mark,
                )
        else:
            draw.line((1113, y + 27, 1113, y + 52), fill=color, width=4)
            draw.line(
                (1102, y + 44, 1113, y + 55, 1124, y + 44), fill=color, width=4
            )
        draw.text(
            (1055, y + 8), title, font=font(30), fill="#f5f3ff", anchor="ra"
        )
        rtl(1055, y + 48, digits(row.files) + " فایل", 23, "#9592b0")
        share = digits(f"{row.percent_tenths / 10:.1f}") + "٪"
        draw.text((525, y + 18), share, font=font(35), fill=color)
    rtl(
        1115,
        1270,
        "پلی‌لیست‌ها جدا شمرده می‌شوند؛ درخواست ناموفق محاسبه نمی‌شود.",
        24,
        "#9490ae",
    )
    stream = BytesIO()
    image.save(stream, format="PNG", optimize=False, compress_level=4)
    return stream.getvalue()
