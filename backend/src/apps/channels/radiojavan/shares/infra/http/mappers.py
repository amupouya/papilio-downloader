from src.apps.channels.radiojavan.catalogue.domain.identities import (
    check_identity,
)
from src.apps.channels.radiojavan.shares.domain.models.targets import (
    ShareTarget,
    TargetKind,
)
from src.apps.channels.radiojavan.shares.infra.http.schemas import Deeplink
from src.shared.media.errors import MediaSourceError


class ShareMapper:
    @staticmethod
    def target(record: Deeplink) -> ShareTarget:
        kind: TargetKind
        match record.type, record.subtype:
            case "mp3", _:
                kind = "song"
            case "video", _:
                kind = "video"
            case "podcast", _:
                kind = "podcast"
            case "playlist", "mp3":
                kind = "playlist"
            case "playlist", "video":
                kind = "video_playlist"
            case _:
                raise MediaSourceError("unsupported_radiojavan_destination")
        identity = str(record.id)
        check_identity(identity)
        return ShareTarget(kind, identity)
