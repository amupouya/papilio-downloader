import re

from src.apps.core.downloader.links.domain.enums.operations import (
    LinkOperation as Op,
)
from src.apps.core.downloader.links.domain.errors import LinkError
from src.apps.core.downloader.links.domain.models.addresses import LinkAddress
from src.apps.core.downloader.links.domain.models.events import LinkTarget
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
        parts = address.parts
        if address.host in {"spotify.link", "spoti.fi"}:
            if len(parts) != 1:
                raise LinkError("unsupported_spotify_link")
            operation = Op.REDIRECT
            key = LinkIdentity.require(parts[0], r"[A-Za-z0-9_-]{1,80}")
        else:
            if parts and re.fullmatch(
                r"intl-[a-zA-Z]{2}(?:-[a-zA-Z]{2})?", parts[0]
            ):
                parts = parts[1:]
            if parts == ("embed",) and (
                uri := cls.uri_parts(
                    LinkIdentity.parameter(address, "uri") or ""
                )
            ):
                kind, key = uri
                operation = Op(kind)
            else:
                if parts and parts[0] == "embed":
                    parts = parts[1:]
                match parts:
                    case [("track" | "album" | "playlist") as resource, code]:
                        operation = Op(resource)
                    case ["user", _, "playlist", code]:
                        operation = Op.PLAYLIST
                    case _:
                        raise LinkError("unsupported_spotify_link")
                key = LinkIdentity.require(code, r"[A-Za-z0-9]{22}")
        return LinkTarget(channel, operation, address.url, key)
