from re import fullmatch
from urllib.parse import urlencode

from anyio import Lock, current_time, fail_after, sleep
from yarl import URL

from src.apps.channels.tiktok.videos.infra.http.mappers import (
    TikTokMediaMapper,
)
from src.apps.channels.tiktok.videos.infra.http.schemas import ResolverReply
from src.shared.infra.http.client import REDIRECT_STATUSES, PublicHTTPClient
from src.shared.infra.http.errors import PublicHTTPError
from src.shared.infra.http.streams import body_chunks
from src.shared.media.errors import MediaSourceError
from src.shared.media.results import MediaCollection


class TikTokResolver:
    _web_hosts = frozenset({"www.tiktok.com", "tiktok.com", "m.tiktok.com"})
    _short_hosts = frozenset({"vm.tiktok.com", "vt.tiktok.com"})

    def __init__(self, http: PublicHTTPClient, endpoint: URL | None) -> None:
        self.http = http
        self.endpoint = endpoint
        self.gate = Lock()
        self.next_start = 0.0

    async def read(
        self, url: str, *, hosts: tuple[str, ...]
    ) -> MediaCollection | None:
        """Resolve a public TikTok URL through the configured provider.

        Args:
            url: Public TikTok video or share URL.
            hosts: Additional allowed media hosts for this channel.
        Returns:
            The resolved media, or None if this resolver is disabled.
        Raises:
            MediaSourceError: The target, provider reply or media is invalid.
        """
        result = None
        endpoint = self.endpoint
        if endpoint is not None:
            result = await self._resolve(endpoint, url, hosts)
        return result

    async def _resolve(
        self, endpoint: URL, url: str, hosts: tuple[str, ...]
    ) -> MediaCollection:
        if (
            endpoint.scheme != "https"
            or not endpoint.host
            or endpoint.user is not None
            or endpoint.query_string
        ):
            raise MediaSourceError("invalid_tiktok_resolver")
        target = self.http.urls.parse(url)
        if (
            target.scheme != "https"
            or target.raw_host not in self._web_hosts | self._short_hosts
        ):
            raise MediaSourceError("invalid_tiktok_resolver_target")
        public_url = target.with_query(None).with_fragment(None)
        try:
            with fail_after(18):
                if self._is_short(public_url):
                    public_url = await self._canonical_video(public_url)
                async with self.gate:
                    await sleep(max(0, self.next_start - current_time()))
                    self.next_start = current_time() + 1.1
                    payload = await self._request(endpoint, public_url)
            reply = ResolverReply.model_validate_json(payload)
        except (PublicHTTPError, TimeoutError, ValueError):
            raise MediaSourceError("tiktok_resolver_unavailable") from None
        video = reply.data
        if reply.code != 0 or video is None or video.images:
            raise MediaSourceError("tiktok_resolver_unavailable")
        identity = public_url.path.rstrip("/").rsplit("/", 1)[-1]
        if identity.isdecimal() and video.id != identity:
            raise MediaSourceError("tiktok_resolver_identity_mismatch")
        return TikTokMediaMapper.collection(
            video, endpoint, (*hosts, endpoint.host, "tikwm.com")
        )

    @classmethod
    def _is_short(cls, url: URL) -> bool:
        return url.raw_host in cls._short_hosts or url.path.startswith("/t/")

    async def _canonical_video(self, url: URL) -> URL:
        for _ in range(4):
            async with self.http.open(str(url)) as response:
                if response.status not in REDIRECT_STATUSES:
                    raise MediaSourceError("tiktok_resolver_unavailable")
                url = self.http.redirect(response)
            if (
                url.scheme != "https"
                or url.raw_host not in self._web_hosts | self._short_hosts
            ):
                raise MediaSourceError("invalid_tiktok_resolver_target")
            if url.raw_host in self._web_hosts and not self._is_short(url):
                video = fullmatch(
                    r"/(?:@[^/]*|share)/video/([0-9]{8,24})/?", url.path
                )
                if video is None:
                    raise MediaSourceError("tiktok_short_video_required")
                result = (
                    URL(f"https://www.tiktok.com/share/video/{video[1]}/")
                    if url.path.startswith("/@/")
                    else url.with_query(None).with_fragment(None)
                )
                break
        else:
            raise MediaSourceError("tiktok_resolver_unavailable")
        return result

    async def _request(self, endpoint: URL, public_url: URL) -> bytes:
        data = urlencode({"url": str(public_url), "hd": "0"}).encode()
        async with self.http.request(
            "POST",
            str(endpoint),
            data=data,
            headers={"Content-Type": "application/x-www-form-urlencoded"},
        ) as response:
            if response.status != 200:
                raise MediaSourceError("tiktok_resolver_unavailable")
            return b"".join(
                [
                    part
                    async for part in body_chunks(
                        response, max_bytes=1024 * 1024
                    )
                ]
            )
