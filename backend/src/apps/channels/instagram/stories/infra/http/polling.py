from json import dumps, loads
from time import time_ns

from anyio import fail_after, move_on_after
from yarl import URL

from src.apps.channels.instagram.stories.infra.http.schemas import (
    ViewerEvent,
    ViewerGuest,
    ViewerHandshake,
    ViewerResult,
)
from src.shared.infra.http.client import PublicHTTPClient
from src.shared.infra.http.errors import PublicHTTPError
from src.shared.infra.http.streams import body_chunks
from src.shared.media.errors import MediaSourceError


class StoryPolling:
    origin = URL("https://insta-stories-viewer.com")

    def __init__(self, http: PublicHTTPClient) -> None:
        self.http = http

    async def search(self, username: str) -> ViewerResult:
        """Read a public story catalogue without account cookies."""
        try:
            with fail_after(32):
                token = ViewerGuest.model_validate_json(
                    await self._message(self.origin / "connect/")
                ).token
                polling = (self.origin / "socket.io/").with_query(
                    EIO=4, transport="polling"
                )
                hello = await self._message(polling)
                if not hello.startswith("0"):
                    raise ValueError
                handshake = ViewerHandshake.model_validate_json(hello[1:])
                connected = polling.update_query(sid=handshake.sid)
                try:
                    result = await self._lookup(connected, username, token)
                    return result
                finally:
                    with move_on_after(1, shield=True):
                        try:
                            await self._message(connected, "41\x1e1")
                        except (PublicHTTPError, MediaSourceError, ValueError):
                            pass
        except (ValueError, PublicHTTPError, TimeoutError):
            raise MediaSourceError(
                "instagram_story_viewer_unavailable"
            ) from None

    async def _lookup(
        self, url: URL, username: str, token: str
    ) -> ViewerResult:
        await self._message(url, "40")
        for _ in range(3):
            packets = (await self._message(url)).split("\x1e")
            if "2" in packets:
                await self._message(url, "3")
            if any(packet.startswith("40") for packet in packets):
                break
        else:
            raise ValueError
        criteria = {
            "username": username,
            "date": time_ns() // 1_000_000,
            "token": token,
            "serverType": "stories",
        }
        await self._message(url, "42" + dumps(["search", criteria]))
        for _ in range(6):
            for packet in (await self._message(url)).split("\x1e"):
                if packet == "2":
                    await self._message(url, "3")
                elif packet.startswith("42"):
                    event = loads(packet[2:])
                    if (
                        isinstance(event, list)
                        and len(event) == 2
                        and event[0] == "searchResult"
                    ):
                        return ViewerEvent.model_validate(event[1]).data
        raise MediaSourceError("instagram_story_viewer_unavailable")

    async def _message(self, url: URL, data: str | None = None) -> str:
        method = "GET" if data is None else "POST"
        target = (
            url.update_query(t=time_ns() // 1_000_000)
            if "EIO" in url.query and data is None
            else url
        )
        headers = {
            "User-Agent": "Mozilla/5.0",
            "Origin": str(self.origin),
            "Referer": str(self.origin) + "/",
        }
        if data is not None:
            headers["Content-Type"] = "text/plain;charset=UTF-8"
        async with self.http.request(
            method,
            str(target),
            headers=headers,
            data=data.encode() if data is not None else None,
        ) as response:
            if response.status != 200:
                raise MediaSourceError("instagram_story_viewer_unavailable")
            body = b"".join(
                [
                    chunk
                    async for chunk in body_chunks(
                        response, max_bytes=1024 * 1024
                    )
                ]
            )
        return body.decode("utf-8")
