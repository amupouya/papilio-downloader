from html import escape

from downloader_bot.domain.screens import Button, Screen
from downloader_bot.presentation import size_text
from downloader_contracts.api import LibraryPage
from downloader_contracts.playlists import PlaylistView


def library_screen(page: LibraryPage, term: str) -> Screen:
    lines = ["<b>📚 کتابخانهٔ فایل‌های دریافت‌شده</b>"]
    if term:
        lines.append(f"جست‌وجو: <i>{escape(term)}</i>")
    if page.items:
        lines.append("")
        for item in page.items:
            kind = "پلی‌لیست" if item.is_collection else "فایل"
            lines.append(
                f"• <b>{escape(item.filename)}</b> · {kind} · "
                f"{size_text(item.bytes)}"
            )
    else:
        lines.append("\nهنوز فایل تأییدشده‌ای در کتابخانه نیست.")
    rows: list[tuple[Button, ...]] = [
        (Button("🔎 جست‌وجو", "lib:search"),),
    ]
    for item in page.items:
        identity = str(item.id)
        rows.append(
            (
                Button("🔁 دریافت دوباره", f"lib:get:{identity}", "primary"),
                Button("➕ افزودن به پلی‌لیست", f"lib:add:{identity}"),
            )
        )
    paging = []
    if page.offset:
        paging.append(Button("‹ قبلی", f"lib:page:{max(0, page.offset - 10)}"))
    if page.has_more:
        paging.append(Button("بعدی ›", f"lib:page:{page.offset + 10}"))
    if paging:
        rows.append(tuple(paging))
    rows.append((Button("🦋 خانه", "menu:home"),))
    return Screen("\n".join(lines), tuple(rows), "header")


def library_playlist_picker(playlists: list[PlaylistView]) -> Screen:
    rows = tuple(
        (Button(f"🎶 {playlist.title}", f"lib:into:{playlist.id}"),)
        for playlist in playlists
    )
    return Screen(
        "<b>افزودن به کدام پلی‌لیست؟</b>",
        (
            *rows,
            (Button("↩️ کتابخانه", "lib:back"),),
            (Button("🦋 خانه", "menu:home"),),
        ),
        "header",
    )
