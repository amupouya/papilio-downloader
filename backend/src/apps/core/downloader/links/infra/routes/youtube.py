from urllib.parse import parse_qs, urlsplit

from src.apps.core.downloader.links.domain.enums.operations import (
    LinkOperation as Op,
)
from src.apps.core.downloader.links.domain.errors import LinkError
from src.apps.core.downloader.links.domain.results.addresses import LinkAddress
from src.apps.core.downloader.links.domain.results.targets import LinkTarget
from src.apps.core.downloader.links.infra.routes.identities import (
    LinkIdentity,
)
from src.shared.enums.channels import DownloadChannel


class YouTubeLinkParser:
    hosts = (
        "youtube.com",
        "m.youtube.com",
        "music.youtube.com",
        "youtu.be",
        "youtube-nocookie.com",
        "gaming.youtube.com",
    )

    _ID = r"[A-Za-z0-9_-]{11}"

    @classmethod
    def parse(cls, address: LinkAddress) -> LinkTarget:
        channel = DownloadChannel.YOUTUBE
        match address.host, address.parts:
            case "youtu.be", [code]:
                key, operation = LinkIdentity.require(code, cls._ID), Op.VIDEO
            case "youtu.be", _:
                raise LinkError("unsupported_youtube_link")
            case _, ["watch"]:
                key = LinkIdentity.require(address.parameter("v"), cls._ID)
                operation = Op.VIDEO
            case _, ["attribution_link"]:
                try:
                    nested = urlsplit(address.parameter("u") or "")
                except ValueError:
                    raise LinkError("unsupported_youtube_link") from None
                if nested.scheme or nested.netloc or nested.path != "/watch":
                    raise LinkError("unsupported_youtube_link")
                values = parse_qs(nested.query).get("v", [])
                key = LinkIdentity.require(
                    values[0] if len(values) == 1 else None, cls._ID
                )
                operation = Op.VIDEO
            case _, ["shorts", code]:
                key, operation = LinkIdentity.require(code, cls._ID), Op.SHORTS
            case _, [("embed" | "v" | "live"), code]:
                key, operation = LinkIdentity.require(code, cls._ID), Op.VIDEO
            case _, ["results"]:
                key = LinkIdentity.search_query(
                    address.parameter("search_query")
                )
                operation = Op.SEARCH
            case _:
                raise LinkError("unsupported_youtube_link")
        return LinkTarget(channel, operation, address.url, key)
