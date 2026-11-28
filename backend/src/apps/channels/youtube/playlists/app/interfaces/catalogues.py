from typing import Protocol

from pydantic import SecretStr

from src.apps.channels.youtube.playlists.domain.results.members import (
    PlaylistMembers,
)


class IYouTubePlaylists(Protocol):
    async def videos(
        self,
        playlist_id: str,
        *,
        seed: str | None = None,
        session: SecretStr | None = None,
    ) -> PlaylistMembers: ...
