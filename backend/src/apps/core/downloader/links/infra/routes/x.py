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


class XLinkParser:
    hosts = (
        "x.com",
        "twitter.com",
        "m.twitter.com",
        "mobile.twitter.com",
        "m.x.com",
        "mobile.x.com",
        "platform.twitter.com",
        "fxtwitter.com",
        "vxtwitter.com",
        "fixupx.com",
        "fixvx.com",
    )

    @classmethod
    def parse(cls, address: LinkAddress) -> LinkTarget:
        channel = DownloadChannel.X
        match address.host, address.parts:
            case "platform.twitter.com", ["embed", "Tweet.html"]:
                post_id = LinkIdentity.parameter(address, "id")
                key = LinkIdentity.require(post_id, r"[0-9]{1,24}")
                operation = Op.POST
            case "platform.twitter.com", _:
                raise LinkError("unsupported_x_link")
            case _, ["i", "spaces", space]:
                key = LinkIdentity.require(space, r"[A-Za-z0-9]{13}")
                operation = Op.SPACE
            case _, (
                [_, ("status" | "statuses"), code, *tail]
                | ["i", "web", "status", code, *tail]
            ):
                if tail and (
                    len(tail) != 2 or tail[0] not in {"photo", "video"}
                ):
                    raise LinkError("unsupported_x_link")
                if tail:
                    LinkIdentity.require(tail[1], r"[0-9]{1,2}")
                key = LinkIdentity.require(code, r"[0-9]{1,24}")
                operation = Op.POST
            case _:
                raise LinkError("unsupported_x_link")
        return LinkTarget(channel, operation, address.url, key)
