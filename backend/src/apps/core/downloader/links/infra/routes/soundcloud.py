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
        pattern = r"[A-Za-z0-9_-]{1,160}"
        owner = None
        match address.host, address.parts:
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
        return LinkTarget(channel, operation, address.url, key, owner=owner)
