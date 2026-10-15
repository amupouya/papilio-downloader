from html import escape

from downloader_bot.domain.screens import Button, Screen
from downloader_bot.presentation import BACK_HOME, digits
from downloader_contracts.playlists import (
    PlaylistShareView,
    SharedPlaylistView,
)


def share_controls(id: str) -> Screen:
    return Screen(
        "🔗 <b>اشتراک پلی‌لیست</b>\n\n"
        "لینک فقط دریافت: دیگران اعضا را دریافت می‌کنند.\n"
        "لینک با افزودن: دارندهٔ لینک می‌تواند عضو اضافه کند.\n\n"
        "🔒 تغییر نام، ترتیب و حذف فقط در اختیار توست.\n"
        "با لغو لینک، دسترسی‌های بعدی بسته می‌شوند.",
        (
            (Button("🔗 لینک فقط دریافت", f"sh:read:{id}"),),
            (Button("＋ اجازهٔ افزودن عضو", f"sh:add:{id}"),),
            (Button("لغو لینک اشتراک", f"sh:revoke:{id}", "danger"),),
            (Button("‹ پلی‌لیست", f"pl:get:{id}"),),
        ),
        "header",
    )


def published_share(
    id: str, value: PlaylistShareView, username: str
) -> Screen:
    url = f"https://t.me/{username}?start=share_{value.token}"
    permission = "دریافت و افزودن عضو" if value.allow_add else "فقط دریافت"
    controls = share_controls(id)
    return Screen(
        "🔗 <b>لینک اشتراک آماده است</b>\n\n"
        f"دسترسی: <b>{permission}</b>\n\n"
        f"<code>{escape(url)}</code>\n\n"
        "این لینک را برای دوستانت بفرست. هر کسی لینک را داشته باشد "
        "به همین دسترسی می‌رسد.",
        controls.buttons,
        "header",
    )


def shared_screen(value: SharedPlaylistView, token: str) -> Screen:
    playlist = value.playlist
    rows = (
        [
            (
                Button(
                    "⬇️ دریافت اعضا",
                    f"sv:get:{token}:{playlist.revision}",
                    "primary",
                ),
            )
        ]
        if playlist.urls
        else []
    )
    if value.can_add:
        rows.append(
            (Button("＋ افزودن لینک", f"sv:add:{token}:{playlist.revision}"),)
        )
    rows.append(BACK_HOME)
    return Screen(
        f"🎶 <b>{escape(playlist.title)}</b>\n\n"
        f"{digits(len(playlist.urls))} عضو · آهنگ و ویدیو\n"
        "دریافت فایل‌ها از سهمیهٔ خودت حساب می‌شود.\n"
        "فایل‌ها جدا و به‌ترتیب ارسال می‌شوند.",
        tuple(rows),
        "header",
    )
