from src.apps.channels.radiojavan.playlists.infra.http.schemas import (
    RadioPlaylist,
)
from src.shared.enums.media import MediaKind
from src.shared.infra.radiojavan.mappers import media
from src.shared.media.errors import MediaSourceError
from src.shared.media.results import MediaCollection


def playlist(record: RadioPlaylist, kind: MediaKind) -> MediaCollection:
    if (
        not record.id
        or record.next is not None
        or any(
            value != len(record.items)
            for value in (record.total, record.count)
            if value is not None
        )
    ):
        raise MediaSourceError("incomplete_radiojavan_playlist")
    return MediaCollection(tuple(media(item, kind) for item in record.items))
