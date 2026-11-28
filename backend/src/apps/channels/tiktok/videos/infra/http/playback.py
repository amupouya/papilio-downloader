from asyncio import timeout
from re import DOTALL, compile

from aiohttp import ClientResponse
from pydantic import ValidationError
from yarl import URL

from src.apps.channels.tiktok.videos.infra.http.mappers import (
    TikTokMediaMapper,
)
from src.apps.channels.tiktok.videos.infra.http.schemas import (
    PlaybackPage,
    PlaybackPost,
    PlaybackVideo,
)
from src.shared.infra.http.client import REDIRECT_STATUSES, PublicHTTPClient
from src.shared.infra.http.errors import PublicHTTPError
from src.shared.infra.http.streams import body_chunks
from src.shared.media.results import MediaCollection


class TikTokPlayback:
    _origin = "https://www.tiktok.com"
    _page_hosts = frozenset(
        {"www.tiktok.com", "vm.tiktok.com", "vt.tiktok.com"}
    )
    _video_path = compile(r"/(?:@[A-Za-z0-9_.]*|share)/video/([0-9]{1,24})/?")
    _media_host = compile(r"v[0-9]+-webapp-prime\.tiktok\.com")
    _payload = compile(
        rb'<script\b[^>]*\bid="__UNIVERSAL_DATA_FOR_REHYDRATION__"[^>]*>'
        rb"(.*?)</script>",
        DOTALL,
    )
    _max_page_bytes = 4 * 1024 * 1024
    _page_timeout_seconds = 12

    def __init__(self, http: PublicHTTPClient) -> None:
        self.http = http

    async def read(
        self, url: str, *, max_height: int | None = None
    ) -> MediaCollection | None:
        """Resolve the original MP4 from the first-party public video page.

        Args:
            url: Validated TikTok video or short link.
            max_height: Optional ceiling on the shorter frame dimension.
        Returns:
            One playable source with its anonymous request headers, or none
            when the page does not provide a matching playable video.
        """
        try:
            async with timeout(self._page_timeout_seconds):
                result = await self._read_page(
                    self.http.urls.parse(url), max_height
                )
        except (PublicHTTPError, TimeoutError, ValidationError):
            result = None
        return result

    async def _read_page(
        self, url: URL, max_height: int | None
    ) -> MediaCollection | None:
        identity = self._video_path.fullmatch(url.path)
        result = None
        for _ in range(5):
            if url.scheme != "https" or url.raw_host not in self._page_hosts:
                break
            address = url.with_query(None).with_fragment(None)
            async with self.http.open(str(address)) as response:
                if response.status in REDIRECT_STATUSES:
                    url = self.http.redirect(response)
                    continue
                landed = self._video_path.fullmatch(address.path)
                if response.status == 200 and landed:
                    result = await self._select(
                        response, (identity or landed)[1], max_height
                    )
                break
        return result

    async def _select(
        self, response: ClientResponse, identity: str, max_height: int | None
    ) -> MediaCollection | None:
        result = None
        cookie = response.cookies.get("tt_chain_token")
        if (
            cookie
            and cookie.value
            and cookie["domain"].lstrip(".") == "tiktok.com"
            and cookie["path"] == "/"
        ):
            post = await self._read_post(response, identity)
            if (
                post
                and post.video
                and (video := self._rendition(post.video, max_height))
                is not None
            ):
                result = TikTokMediaMapper.playback(
                    post,
                    video,
                    (
                        ("Cookie", f"{cookie.key}={cookie.coded_value}"),
                        ("Origin", self._origin),
                        ("Referer", f"{self._origin}/"),
                    ),
                    self._resolutions(post.video),
                )
        return result

    def _resolutions(self, video: PlaybackVideo) -> tuple[int, ...]:
        return tuple(
            sorted(
                {
                    min(item.address.width, item.address.height)
                    for item in video.variants or ()
                    if any(
                        self._is_playback_url(url) for url in item.address.urls
                    )
                }
            )
        )

    def _rendition(
        self, video: PlaybackVideo, max_height: int | None
    ) -> PlaybackVideo | None:
        result = video if self._is_playback_url(video.url) else None
        if max_height is not None:
            candidates = sorted(
                video.variants or (),
                key=lambda item: (
                    min(item.address.width, item.address.height),
                    item.codec == "h264",
                    item.bitrate,
                ),
                reverse=True,
            )
            for variant in candidates:
                address = variant.address
                if min(address.width, address.height) > max_height:
                    continue
                url = next(
                    (
                        item
                        for item in address.urls
                        if self._is_playback_url(item)
                    ),
                    None,
                )
                if url is not None:
                    result = video.model_copy(
                        update={
                            "url": url,
                            "width": address.width,
                            "height": address.height,
                            "size": address.size,
                        }
                    )
                    break
        return result

    async def _read_post(
        self, response: ClientResponse, identity: str
    ) -> PlaybackPost | None:
        html = b"".join(
            [
                part
                async for part in body_chunks(
                    response, max_bytes=self._max_page_bytes
                )
            ]
        )
        result = None
        if match := self._payload.search(html):
            page = PlaybackPage.model_validate_json(match[1])
            post = page.post
            if (
                page.status == 0
                and post
                and post.id == identity
                and post.images is None
            ):
                result = post
        return result

    def _is_playback_url(self, url: str) -> bool:
        try:
            target = self.http.urls.parse(url)
            valid = (
                target.scheme == "https"
                and self._media_host.fullmatch(target.raw_host or "")
                is not None
            )
        except PublicHTTPError:
            valid = False
        return valid
