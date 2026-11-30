from collections.abc import Callable

from src.apps.core.downloader.links.domain.enums.operations import (
    LinkOperation as Op,
)
from src.apps.core.downloader.links.domain.errors import LinkError
from src.apps.core.downloader.links.domain.models.addresses import LinkAddress
from src.apps.core.downloader.links.domain.models.events import LinkTarget
from src.apps.core.downloader.links.infra.routes.identities import (
    LinkIdentity,
)
from src.apps.core.downloader.links.infra.routes.instagram import (
    InstagramLinkParser,
)
from src.apps.core.downloader.links.infra.routes.pinterest import (
    PinterestLinkParser,
)
from src.apps.core.downloader.links.infra.routes.radiojavan import (
    RadioJavanLinkParser,
)
from src.apps.core.downloader.links.infra.routes.soundcloud import (
    SoundCloudLinkParser,
)
from src.apps.core.downloader.links.infra.routes.spotify import (
    SpotifyLinkParser,
)
from src.apps.core.downloader.links.infra.routes.threads import (
    ThreadsLinkParser,
)
from src.apps.core.downloader.links.infra.routes.tiktok import (
    TikTokLinkParser,
)
from src.apps.core.downloader.links.infra.routes.x import XLinkParser
from src.apps.core.downloader.links.infra.routes.youtube import (
    YouTubeLinkParser,
)
from src.shared.enums.channels import DownloadChannel


class LinkRouter:
    _PARSERS = (
        YouTubeLinkParser,
        InstagramLinkParser,
        XLinkParser,
        ThreadsLinkParser,
        PinterestLinkParser,
        SoundCloudLinkParser,
        SpotifyLinkParser,
        TikTokLinkParser,
        RadioJavanLinkParser,
    )
    _ROUTES: dict[str, Callable[[LinkAddress], LinkTarget]] = {
        host: parser.parse for parser in _PARSERS for host in parser.hosts
    }
    _SHORTENERS = frozenset(
        {"t.co", "bit.ly", "tinyurl.com", "is.gd", "v.gd", "ow.ly", "buff.ly"}
    )
    hosts = frozenset(_ROUTES) | _SHORTENERS

    @classmethod
    def route(cls, address: LinkAddress) -> LinkTarget:
        parser = cls._ROUTES.get(address.host)
        if parser is not None:
            result = parser(address)
        elif address.host in cls._SHORTENERS:
            if len(address.parts) != 1:
                raise LinkError("unsupported_short_link")
            key = LinkIdentity.require(
                address.parts[0], r"[A-Za-z0-9_-]{1,100}"
            )
            result = LinkTarget(
                DownloadChannel.PH, Op.REDIRECT, address.url, key
            )
        else:
            result = cls._public_source(address)
        return result

    @staticmethod
    def _public_source(address: LinkAddress) -> LinkTarget:
        last = address.parts[-1].lower() if address.parts else ""
        if last.endswith(".m3u8"):
            operation = Op.HLS
        elif last.endswith(".mpd"):
            operation = Op.DASH
        else:
            operation = Op.PROBE
        return LinkTarget(DownloadChannel.PH, operation, address.url)
