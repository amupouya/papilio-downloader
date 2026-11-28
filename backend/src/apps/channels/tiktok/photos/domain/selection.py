from src.shared.enums.media import MediaKind
from src.shared.media.errors import MediaSourceError
from src.shared.media.results import MediaCollection


class TikTokPhotoSelection:
    @staticmethod
    def check(result: MediaCollection) -> None:
        """Require at least one slide and permit the original soundtrack."""
        kinds = [item.kind for item in result.items]
        if (
            MediaKind.PHOTO not in kinds
            or any(
                kind not in (MediaKind.PHOTO, MediaKind.AUDIO)
                for kind in kinds
            )
            or kinds.count(MediaKind.AUDIO) > 1
        ):
            raise MediaSourceError("unexpected_tiktok_photo_media")
