from src.apps.core.downloader.links.domain.enums.operations import (
    LinkOperation as Op,
)
from src.apps.core.downloader.links.domain.errors import LinkError
from src.apps.core.downloader.links.domain.models.addresses import LinkAddress
from src.apps.core.downloader.links.domain.models.events import LinkTarget
from src.apps.core.downloader.links.infra.routes.identities import (
    LinkIdentity,
)
from src.apps.core.downloader.links.infra.urls.parsers import URLParser
from src.shared.enums.channels import DownloadChannel
from src.shared.infra.http.network import PublicURL


class SoundCloudLinkParser:
    _web = (
        "soundcloud.com",
        "m.soundcloud.com",
    )
    _api = ("api.soundcloud.com", "api-v2.soundcloud.com")
    _players = (
        "w.soundcloud.com",
        "player.soundcloud.com",
        "p.soundcloud.com",
    )
    hosts = (
        *_web,
        *_api,
        *_players,
        "on.soundcloud.com",
        "snd.sc",
    )
    _media_urls = URLParser(PublicURL(), frozenset((*_web, *_api)))

    @classmethod
    def _player_source(cls, address: LinkAddress) -> LinkAddress:
        url = LinkIdentity.parameter(address, "url")
        if address.parts != ("player",) or url is None:
            raise LinkError("unsupported_soundcloud_link")
        source = cls._media_urls.parse(url)
        if source.host not in (*cls._web, *cls._api):
            raise LinkError("unsupported_soundcloud_link")
        return source

    @classmethod
    def parse(cls, address: LinkAddress) -> LinkTarget:
        """Classify a public permalink, share or player embed."""
        channel = DownloadChannel.SOUNDCLOUD
        pattern = r"[A-Za-z0-9_-]{1,160}"
        owner = None
        if address.host in cls._players:
            address = cls._player_source(address)
        url = address.url
        match address.host, address.parts:
            case host, [("tracks" | "playlists") as resource, code] if (
                host in cls._api
            ):
                identity = code.removeprefix(f"soundcloud:{resource}:")
                key = LinkIdentity.require(identity, r"[1-9][0-9]{0,19}")
                operation = Op.TRACK if resource == "tracks" else Op.SET
                url = f"https://api-v2.soundcloud.com/{resource}/{key}"
            case host, _ if host in cls._api:
                raise LinkError("unsupported_soundcloud_link")
            case ("on.soundcloud.com" | "snd.sc") as short, [code]:
                key = LinkIdentity.require(code, r"[A-Za-z0-9_-]{1,48}")
                operation = (
                    Op.SHORT_LINK
                    if short == "on.soundcloud.com"
                    else Op.REDIRECT
                )
            case (("on.soundcloud.com" | "snd.sc"), _):
                raise LinkError("unsupported_soundcloud_link")
            case _, (["search"] | ["search", "sounds"]):
                operation = Op.SEARCH
                key = LinkIdentity.search_query(
                    LinkIdentity.parameter(address, "q")
                )
            case _, [account, "sets", code]:
                operation, key = Op.SET, LinkIdentity.require(code, pattern)
                owner = LinkIdentity.require(account, pattern)
            case _, [account, code] if code not in {
                "tracks",
                "sets",
                "albums",
                "reposts",
                "likes",
            }:
                operation, key = Op.TRACK, LinkIdentity.require(code, pattern)
                owner = LinkIdentity.require(account, pattern)
            case _:
                raise LinkError("unsupported_soundcloud_link")
        return LinkTarget(channel, operation, url, key, owner=owner)
