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


class TikTokLinkParser:
    hosts = (
        "tiktok.com",
        "m.tiktok.com",
        "tiktokv.com",
        "vm.tiktok.com",
        "vt.tiktok.com",
    )

    _VIDEO = r"[0-9]{1,24}"

    @classmethod
    def parse(cls, address: LinkAddress) -> LinkTarget:
        channel = DownloadChannel.TIKTOK
        if address.host in {"vm.tiktok.com", "vt.tiktok.com"}:
            match address.parts:
                case [code]:
                    key = LinkIdentity.require(code, r"[A-Za-z0-9_]{1,48}")
                    return LinkTarget(
                        channel,
                        Op.SHORT_LINK,
                        address.url,
                        key,
                        short_variant=address.host[:2],
                    )
            raise LinkError("unsupported_tiktok_link")
        match address.parts:
            case ["t", code]:
                key = LinkIdentity.require(code, r"[A-Za-z0-9_]{1,48}")
                return LinkTarget(
                    channel,
                    Op.SHORT_LINK,
                    address.url,
                    key,
                    short_variant="web",
                )
            case [owner, "video", code] if owner.startswith("@"):
                user = LinkIdentity.require(owner[1:], r"[A-Za-z0-9_.]{1,40}")
                return LinkTarget(
                    channel,
                    Op.VIDEO,
                    address.url,
                    LinkIdentity.require(code, cls._VIDEO),
                    owner=user,
                )
            case (
                ["share", "video", code]
                | ["embed", "v2", code]
                | ["embed", code]
            ):
                return LinkTarget(
                    channel,
                    Op.VIDEO_SHARE,
                    address.url,
                    LinkIdentity.require(code, cls._VIDEO),
                )
            case ["v", filename] if filename.endswith(".html"):
                return LinkTarget(
                    channel,
                    Op.VIDEO_SHARE,
                    address.url,
                    LinkIdentity.require(filename[:-5], cls._VIDEO),
                )
        raise LinkError("unsupported_tiktok_link")
