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


class RadioJavanLinkParser:
    hosts = ("radiojavan.com", "play.radiojavan.com", "rj.app")

    _VALUE = r"[A-Za-z0-9_.+~-]{1,180}"

    @classmethod
    def parse(cls, address: LinkAddress) -> LinkTarget:
        channel = DownloadChannel.RADIOJAVAN
        variant = None
        match address.host, address.parts:
            case "rj.app", [("m" | "v" | "p") as short, code] if code not in {
                ".",
                "..",
            }:
                operation, variant = Op.SHORT_LINK, short
            case "rj.app", _:
                raise LinkError("unsupported_radiojavan_link")
            case _, (["song", code] | ["mp3s", "mp3", code]):
                operation = Op.SONG
            case _, (["video", code] | ["videos", "video", code]):
                operation = Op.VIDEO
            case _, (["podcast", code] | ["podcasts", "podcast", code]):
                operation = Op.PODCAST
            case _, ["playlist", "mp3", code]:
                operation = Op.PLAYLIST
            case _, ["playlist", "video", code]:
                operation = Op.VIDEO_PLAYLIST
            case _:
                raise LinkError("unsupported_radiojavan_link")
        if code in {".", ".."}:
            raise LinkError("invalid_source_identity")
        return LinkTarget(
            channel,
            operation,
            address.url,
            LinkIdentity.require(code, cls._VALUE),
            short_variant=variant,
        )
