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


class XLinkParser:
    hosts = (
        "x.com",
        "twitter.com",
        "mobile.twitter.com",
        "fxtwitter.com",
        "vxtwitter.com",
        "fixupx.com",
        "fixvx.com",
    )

    @classmethod
    def parse(cls, address: LinkAddress) -> LinkTarget:
        channel = DownloadChannel.X
        match address.parts:
            case ["i", "spaces", space]:
                key = LinkIdentity.require(space, r"[A-Za-z0-9]{13}")
                return LinkTarget(channel, Op.SPACE, address.url, key)
            case [_, ("status" | "statuses"), code, *tail] | [
                "i",
                "web",
                "status",
                code,
                *tail,
            ]:
                if tail and (
                    len(tail) != 2 or tail[0] not in {"photo", "video"}
                ):
                    raise LinkError("unsupported_x_link")
                if tail:
                    LinkIdentity.require(tail[1], r"[0-9]{1,2}")
                key = LinkIdentity.require(code, r"[0-9]{1,24}")
                return LinkTarget(channel, Op.POST, address.url, key)
        raise LinkError("unsupported_x_link")
