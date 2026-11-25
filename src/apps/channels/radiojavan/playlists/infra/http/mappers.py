from src.apps.channels.radiojavan.playlists.domain.members import (
    require_complete_playlist,
)
from src.apps.channels.radiojavan.playlists.infra.http.schemas import (
    RadioPlaylist,
)
from src.shared.enums.media import MediaKind
from src.shared.infra.radiojavan.mappers import media
from src.shared.media.results import MediaCollection


def playlist(record: RadioPlaylist, kind: MediaKind) -> MediaCollection:
    require_complete_playlist(
        record.id,
        len(record.items),
        total=record.total,
        count=record.count,
        next_page=record.next,
    )
    return MediaCollection(tuple(media(item, kind) for item in record.items))
