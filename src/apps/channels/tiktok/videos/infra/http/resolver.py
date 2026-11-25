from urllib.parse import urlencode

from anyio import Lock, current_time, fail_after, sleep
from yarl import URL

from src.apps.channels.tiktok.videos.infra.http.schemas import ResolverReply
from src.shared.infra.http.client import PublicHTTPClient
from src.shared.infra.http.errors import PublicHTTPError
from src.shared.infra.http.streams import body_chunks
from src.shared.infra.media.mappers import MediaSourceMapper
from src.shared.media.errors import MediaSourceError
from src.shared.media.results import MediaCollection


class TikTokResolver:
    def __init__(self, http: PublicHTTPClient, endpoint: URL | None) -> None:
        self.http = http
        self.endpoint = endpoint
        self.gate = Lock()
        self.next_start = 0.0

    async def read(
        self, url: str, *, hosts: tuple[str, ...]
    ) -> MediaCollection | None:
        """Resolve only a public TikTok URL, without caller credentials."""
        endpoint = self.endpoint
        if endpoint is None:
            return None
        if (
            endpoint.scheme != "https"
            or not endpoint.host
            or endpoint.user is not None
            or endpoint.query_string
        ):
            raise MediaSourceError("invalid_tiktok_resolver")
        target = self.http.urls.parse(url)
        if target.scheme != "https" or target.raw_host not in {
            "www.tiktok.com",
            "tiktok.com",
            "vm.tiktok.com",
            "vt.tiktok.com",
        }:
            raise MediaSourceError("invalid_tiktok_resolver_target")
        public_url = target.with_query(None).with_fragment(None)
        try:
            with fail_after(18):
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
        identity = target.path.rstrip("/").rsplit("/", 1)[-1]
        if identity.isdecimal() and video.id != identity:
            raise MediaSourceError("tiktok_resolver_identity_mismatch")
        media = endpoint.join(URL(video.play, encoded=True))
        return MediaSourceMapper.collection(
            {
                "url": str(media),
                "ext": "mp4",
                "id": video.id,
                "title": video.title,
                "description": video.title,
                "duration": video.duration,
                "filesize": video.size or None,
                "thumbnail": video.cover,
                "uploader": video.author.nickname if video.author else None,
                "uploader_id": video.author.unique_id
                if video.author
                else None,
                "upload_date": str(video.create_time)
                if video.create_time
                else None,
                "view_count": video.play_count,
                "like_count": video.digg_count,
                "comment_count": video.comment_count,
                "share_count": video.share_count,
                "download_count": video.download_count,
            },
            hosts=(*hosts, endpoint.host, "tikwm.com"),
        )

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
