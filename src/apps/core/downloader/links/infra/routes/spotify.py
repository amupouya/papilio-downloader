import re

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


class SpotifyLinkParser:
    hosts = (
        "open.spotify.com",
        "play.spotify.com",
        "spotify.link",
        "spoti.fi",
    )

    URI_PATTERN = r"spotify:(track|album|playlist):([A-Za-z0-9]{22})"
    _URI = re.compile(URI_PATTERN, re.IGNORECASE)

    @classmethod
    def uri_parts(cls, value: str) -> tuple[str, str] | None:
        match = cls._URI.fullmatch(value)
        return (match[1].lower(), match[2]) if match else None

    @classmethod
    def parse(cls, address: LinkAddress) -> LinkTarget:
        channel = DownloadChannel.SPOTIFY
        if address.host in {"spotify.link", "spoti.fi"}:
            match address.parts:
                case [code]:
                    key = LinkIdentity.require(code, r"[A-Za-z0-9_-]{1,80}")
                    return LinkTarget(channel, Op.REDIRECT, address.url, key)
            raise LinkError("unsupported_spotify_link")
        parts = address.parts
        if parts and re.fullmatch(
            r"intl-[a-zA-Z]{2}(?:-[a-zA-Z]{2})?", parts[0]
        ):
            parts = parts[1:]
        if parts == ("embed",):
            uri = cls.uri_parts(address.parameter("uri") or "")
            if uri is not None:
                return LinkTarget(channel, Op(uri[0]), address.url, uri[1])
        if parts and parts[0] == "embed":
            parts = parts[1:]
        match parts:
            case [(("track" | "album" | "playlist") as kind), code]:
                key = LinkIdentity.require(code, r"[A-Za-z0-9]{22}")
                return LinkTarget(channel, Op(kind), address.url, key)
            case ["user", _, "playlist", code]:
                key = LinkIdentity.require(code, r"[A-Za-z0-9]{22}")
                return LinkTarget(channel, Op.PLAYLIST, address.url, key)
        raise LinkError("unsupported_spotify_link")
