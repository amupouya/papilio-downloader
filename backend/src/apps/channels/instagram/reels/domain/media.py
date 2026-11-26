from src.shared.enums.media import MediaKind
from src.shared.media.errors import MediaSourceError
from src.shared.media.results import MediaCollection


def check_reel_media(page: MediaCollection) -> None:
    if len(page.items) != 1 or page.items[0].kind is not MediaKind.VIDEO:
        raise MediaSourceError("unexpected_reel_media")
