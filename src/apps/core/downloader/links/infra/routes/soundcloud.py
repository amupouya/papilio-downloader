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


class SoundCloudLinkParser:
    hosts = (
        "soundcloud.com",
        "m.soundcloud.com",
        "on.soundcloud.com",
        "snd.sc",
    )

    @classmethod
    def parse(cls, address: LinkAddress) -> LinkTarget:
        channel = DownloadChannel.SOUNDCLOUD
        if address.host in {"on.soundcloud.com", "snd.sc"}:
            match address.parts:
                case [code]:
                    key = LinkIdentity.require(code, r"[A-Za-z0-9_-]{1,48}")
                    operation = (
                        Op.SHORT_LINK
                        if address.host == "on.soundcloud.com"
                        else Op.REDIRECT
                    )
                    return LinkTarget(channel, operation, address.url, key)
            raise LinkError("unsupported_soundcloud_link")
        match address.parts:
            case ["search"] | ["search", "sounds"]:
                query = LinkIdentity.search_query(address.parameter("q"))
                return LinkTarget(channel, Op.SEARCH, address.url, query)
            case [owner, "sets", code]:
                operation = Op.SET
            case [owner, code] if code not in {
                "tracks",
                "sets",
                "albums",
                "reposts",
                "likes",
            }:
                operation = Op.TRACK
            case _:
                raise LinkError("unsupported_soundcloud_link")
        pattern = r"[A-Za-z0-9_-]{1,160}"
        return LinkTarget(
            channel,
            operation,
            address.url,
            LinkIdentity.require(code, pattern),
            owner=LinkIdentity.require(owner, pattern),
        )
