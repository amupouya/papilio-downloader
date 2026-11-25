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
        if address.host == "youtu.be":
            match address.parts:
                case [code]:
                    return LinkTarget(
                        channel,
                        Op.VIDEO,
                        address.url,
                        LinkIdentity.require(code, cls._ID),
                    )
            raise LinkError("unsupported_youtube_link")
        match address.parts:
            case ["watch"]:
                key = LinkIdentity.require(address.parameter("v"), cls._ID)
                operation = Op.VIDEO
            case ["attribution_link"]:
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
            case ["shorts", code]:
                key, operation = LinkIdentity.require(code, cls._ID), Op.SHORTS
            case [("embed" | "v" | "live"), code]:
                key, operation = LinkIdentity.require(code, cls._ID), Op.VIDEO
            case ["results"]:
                key = LinkIdentity.search_query(
                    address.parameter("search_query")
                )
                operation = Op.SEARCH
            case _:
                raise LinkError("unsupported_youtube_link")
        return LinkTarget(channel, operation, address.url, key)
