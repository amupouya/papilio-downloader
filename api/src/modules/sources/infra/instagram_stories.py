"""Read the public viewer's ordinary Socket.IO catalogue without a browser."""

import json
import re
import time
from typing import Any
from urllib.parse import quote

from yt_dlp.networking import Request

VIEWER = "https://insta-stories-viewer.com"
MEDIA = "https://cdn.iqsaved.com/img2.php?url="
HEADERS = {"User-Agent": "Mozilla/5.0", "Referer": VIEWER + "/"}


class StoryCatalogue:
    def __init__(self, client: Any):
        self.client = client
        self.deadline = time.monotonic() + 35

    def request(self, path: str, data: str | None = None) -> str:
        remaining = self.deadline - time.monotonic()
        if remaining <= 0:
            raise ValueError("source_unavailable")
        request = Request(
            VIEWER + path,
            data=data.encode("utf-8") if data is not None else None,
            headers={
                **HEADERS,
                "Origin": VIEWER,
                "Content-Type": "text/plain;charset=UTF-8",
            },
            extensions={"timeout": min(8, remaining)},
        )
        with self.client.urlopen(request) as response:
            body = response.read(1_000_001)
        if len(body) > 1_000_000:
            raise ValueError("incomplete_catalogue")
        return body.decode("utf-8")

    def stories(self, username: str) -> dict[str, Any]:
        token = json.loads(self.request("/connect/")).get("token")
        if not isinstance(token, str) or not 0 < len(token) <= 8192:
            raise ValueError("source_unavailable")
        path = "/socket.io/?EIO=4&transport=polling"
        handshake = self.request(path)
        if not handshake.startswith("0"):
            raise ValueError("source_unavailable")
        sid = json.loads(handshake[1:]).get("sid")
        if not isinstance(sid, str) or not re.fullmatch(r"[\w-]{1,128}", sid):
            raise ValueError("source_unavailable")
        path += "&sid=" + quote(sid, safe="")
        try:
            self.request(path, "40")
            if not self.request(path).startswith("40"):
                raise ValueError("source_unavailable")
            self.request(
                path,
                "42"
                + json.dumps(
                    [
                        "search",
                        {
                            "username": username,
                            "date": int(time.time() * 1000),
                            "token": token,
                            "serverType": "stories",
                        },
                    ]
                ),
            )
            result = self.receive(path)
        finally:
            # Close this short-lived polling session; never persist its token.
            try:
                self.request(path, "41\x1e1")
            except Exception:
                pass
        return result

    def receive(self, path: str) -> dict[str, Any]:
        for _ in range(6):
            packets = self.request(path).split("\x1e")
            for packet in packets:
                if packet == "2":
                    self.request(path, "3")
                if not packet.startswith("42"):
                    continue
                event = json.loads(packet[2:])
                if (
                    isinstance(event, list)
                    and len(event) == 2
                    and event[0] == "searchResult"
                ):
                    return event[1]["data"]
        raise ValueError("source_unavailable")


def story_entry(item: dict, username: str) -> dict[str, Any]:
    identity = item.get("id")
    video = item.get("is_video")
    if not isinstance(identity, str) or not identity.isdecimal():
        raise ValueError("incomplete_catalogue")
    if not isinstance(video, bool):
        raise ValueError("incomplete_catalogue")
    token = item.get("video_url" if video else "display_url")
    if not isinstance(token, str) or not 0 < len(token) <= 16000:
        raise ValueError("incomplete_catalogue")
    entry = {
        "id": identity,
        "title": f"{username} · {identity}",
        "uploader": username,
        "timestamp": item.get("taken_at"),
        "url": MEDIA + quote(token, safe=""),
        "ext": "mp4" if video else "jpg",
        "protocol": "https",
        "http_headers": HEADERS,
    }
    if video:
        cover = item.get("display_url")
        if isinstance(cover, str) and 0 < len(cover) <= 16000:
            entry["thumbnail"] = MEDIA + quote(cover, safe="")
    else:
        filename = str(item.get("display_url_filename") or "image.jpg")
        extension = filename.rsplit(".", 1)[-1].lower()
        if extension not in {"jpg", "jpeg", "png", "webp"}:
            raise ValueError("unsupported_source")
        entry.update(ext=extension, papilio_image=True)
    return entry


def anonymous_stories(
    client: Any, username: str, identity: str | None
) -> dict[str, Any]:
    data = StoryCatalogue(client).stories(username)
    user = data.get("user") or {}
    if (
        data.get("status") != "success"
        or data.get("serverType") != "stories"
        or str(data.get("username")).lower() != username.lower()
        or str(user.get("username")).lower() != username.lower()
        or user.get("is_private") is not False
    ):
        raise ValueError("source_unavailable")
    items = user.get("reels")
    if not isinstance(items, list) or not items:
        raise ValueError("source_unavailable")
    if len(items) > 50:
        raise ValueError("collection_unsupported")
    if identity:
        matches = [item for item in items if item.get("id") == identity]
        if len(matches) != 1:
            raise ValueError("source_unavailable")
        result = story_entry(matches[0], username)
    else:
        entries = [story_entry(item, username) for item in items]
        if len({entry["id"] for entry in entries}) != len(entries):
            raise ValueError("incomplete_catalogue")
        result = {
            "_type": "playlist",
            "id": username,
            "title": f"{username} · Instagram stories",
            "entries": entries,
        }
    return result
