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
        variant = user = None
        match address.host, address.parts:
            case ("vm.tiktok.com" | "vt.tiktok.com") as short, [code]:
                operation, variant = Op.SHORT_LINK, short[:2]
                key = LinkIdentity.require(code, r"[A-Za-z0-9_]{1,48}")
            case (("vm.tiktok.com" | "vt.tiktok.com"), _):
                raise LinkError("unsupported_tiktok_link")
            case _, ["t", code]:
                operation, variant = Op.SHORT_LINK, "web"
                key = LinkIdentity.require(code, r"[A-Za-z0-9_]{1,48}")
            case _, [owner, ("video" | "photo") as kind, code] if (
                owner.startswith("@")
            ):
                user = LinkIdentity.require(owner[1:], r"[A-Za-z0-9_.]{1,40}")
                operation, key = (
                    Op.PHOTO if kind == "photo" else Op.VIDEO,
                    LinkIdentity.require(code, cls._VIDEO),
                )
            case _, ["share", "photo", code]:
                operation, key = (
                    Op.PHOTO,
                    LinkIdentity.require(code, cls._VIDEO),
                )
            case _, (
                ["share", "video", code]
                | ["embed", "v2", code]
                | ["embed", code]
            ):
                operation = Op.VIDEO_SHARE
                key = LinkIdentity.require(code, cls._VIDEO)
            case _, ["v", filename] if filename.endswith(".html"):
                operation = Op.VIDEO_SHARE
                key = LinkIdentity.require(filename[:-5], cls._VIDEO)
            case _:
                raise LinkError("unsupported_tiktok_link")
        return LinkTarget(
            channel,
            operation,
            address.url,
            key,
            owner=user,
            short_variant=variant,
        )
