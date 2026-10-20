from html import escape
from urllib.parse import urlsplit

from downloader_bot.domain.screens import Button, Screen
from downloader_bot.presentation import BACK_HOME, digits
from downloader_contracts.playlists import PlaylistView


def source_label(url: str) -> str:
    host = (urlsplit(url).hostname or "").lower().removeprefix("www.")
    for domain, label in [
        ("youtube.com", "YouTube"),
        ("youtu.be", "YouTube"),
        ("soundcloud.com", "SoundCloud"),
        ("spotify.com", "Spotify"),
        ("instagram.com", "Instagram"),
        ("twitter.com", "X"),
        ("x.com", "X"),
        ("tiktok.com", "TikTok"),
        ("radiojavan.com", "RadioJavan"),
        ("pinterest.com", "Pinterest"),
    ]:
        if host == domain or host.endswith("." + domain):
            return label
    return "لینک مستقیم"


def playlists_screen(values: list[PlaylistView]) -> Screen:
    rows = [(Button("＋ پلی‌لیست جدید", "pl:new", "primary"),)]
    rows.extend(
        (
            Button(
                f"🎶 {p.title[:36]} · {digits(len(p.urls))}", f"pl:get:{p.id}"
            ),
        )
        for p in values
    )
    rows.append(BACK_HOME)
    text = "🎶 <b>پلی‌لیست‌های من</b>\n\n"
    text += (
        "آهنگ و ویدیوهای موردعلاقه‌ات را کنار هم بچین.\n"
        "هر پلی‌لیست را با یک دکمه، به‌ترتیب دریافت کن."
    )
    if not values:
        text += "\n\n✨ اولین مجموعه‌ات را بساز."
    else:
        text += f"\n\n<b>{digits(len(values))} پلی‌لیست</b> در کتابخانه‌ات"
    return Screen(text, tuple(rows), "header")


def playlist_screen(value: PlaylistView, offset: int = 0) -> Screen:
    offset = max(0, min(offset, max(0, (len(value.urls) - 1) // 10 * 10)))
    text = f"🎶 <b>{escape(value.title)}</b>\n"
    text += f"{digits(len(value.urls))} لینک · آهنگ و ویدیو\n\n"
    visible = value.urls[offset : offset + 10]
    members = {member.url: member for member in value.members}
    labels = {
        url: escape((member.title or member.filename)[:30])
        for url, member in members.items()
    }
    text += (
        "\n".join(
            f'{digits(index + 1)} · <a href="{escape(url, quote=True)}">'
            f"{labels.get(url, source_label(url))}</a>"
            for index, url in enumerate(visible, offset)
        )
        if visible
        else (
            "هنوز فایلی اضافه نکرده‌ای.\n"
            "لینک اولین آهنگ یا ویدیو را اضافه کن ✨"
        )
    )
    text += "\n\nفایل‌ها جدا و به‌ترتیب ارسال می‌شوند."
    base = f"{value.id}:{value.revision}"
    rows = []
    if value.urls:
        rows.append(
            (Button("⬇️ دریافت همهٔ فایل‌ها", f"pl:download:{base}", "primary"),)
        )
        rows.append((Button("🆕 فقط اعضای تازه", f"pl:new:{base}"),))
    rows.append(
        (
            Button("＋ افزودن لینک", f"pl:add:{base}"),
            Button("✎ نام پلی‌لیست", f"pl:rename:{base}"),
        )
    )
    rows.extend(
        (
            Button(
                f"↕ {digits(index + 1)} · {source_label(url)}",
                f"pl:entry:{base}:{index}",
            ),
        )
        for index, url in enumerate(visible, offset)
    )
    rows.extend(
        (
            Button(
                f"⬇️ {digits(index + 1)} · دریافت این فایل",
                f"lib:get:{members[url].item_id}",
                "primary",
            ),
        )
        for index, url in enumerate(visible, offset)
        if url in members
    )
    page = []
    if offset:
        page.append(Button("‹ قبلی", f"pl:page:{value.id}:{offset - 10}"))
    if offset + 10 < len(value.urls):
        page.append(Button("بعدی ›", f"pl:page:{value.id}:{offset + 10}"))
    if page:
        rows.append(tuple(page))
    rows.append((Button("🔗 اشتراک پلی‌لیست", f"sh:open:{value.id}"),))
    rows.append((Button("حذف پلی‌لیست", f"pl:confirm:{base}", "danger"),))
    rows.append((Button("🎶 پلی‌لیست‌های من", "pl:list"), *BACK_HOME))
    return Screen(text, tuple(rows), "header")


def playlist_entry_screen(value: PlaylistView, position: int) -> Screen:
    if not 0 <= position < len(value.urls):
        return playlist_screen(value)
    base = f"{value.id}:{value.revision}:{position}"
    text = (
        f"↕ <b>ترتیب فایل‌ها</b>\n\n{escape(value.title)}\n"
        f"فایل {digits(position + 1)} از {digits(len(value.urls))}\n\n"
    )
    text += (
        f'<a href="{escape(value.urls[position], quote=True)}">'
        f"{source_label(value.urls[position])} · بازکردن لینک</a>"
    )
    movement = []
    if position:
        movement.append(Button("↑ یک جایگاه بالاتر", f"pl:up:{base}"))
    if position + 1 < len(value.urls):
        movement.append(Button("↓ یک جایگاه پایین‌تر", f"pl:down:{base}"))
    rows = []
    member = next(
        (item for item in value.members if item.url == value.urls[position]),
        None,
    )
    if member is not None:
        text += f"\n\n<b>{escape((member.title or member.filename)[:100])}</b>"
        rows.append(
            (
                Button(
                    "⬇️ دریافت این فایل", f"lib:get:{member.item_id}", "primary"
                ),
            )
        )
    if movement:
        rows.append(tuple(movement))
    rows.append((Button("حذف این لینک", f"pl:remove:{base}", "danger"),))
    rows.append((Button("‹ برگشت به پلی‌لیست", f"pl:get:{value.id}"),))
    return Screen(text, tuple(rows), "header")


def playlist_delete_screen(value: PlaylistView) -> Screen:
    return Screen(
        f"🗑 <b>حذف پلی‌لیست</b>\n\n«{escape(value.title)}» "
        f"با {digits(len(value.urls))} لینک از کتابخانه‌ات حذف شود؟",
        (
            (
                Button(
                    "حذف پلی‌لیست",
                    f"pl:delete:{value.id}:{value.revision}",
                    "danger",
                ),
            ),
            (Button("نگهش دار", f"pl:get:{value.id}"),),
        ),
        "header",
    )
