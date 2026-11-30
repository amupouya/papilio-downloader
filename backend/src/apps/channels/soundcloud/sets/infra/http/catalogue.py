from re import fullmatch

from yarl import URL

from src.apps.channels.soundcloud.sets.domain.models.members import (
    SoundCloudMember,
    SoundCloudSet,
)
from src.apps.channels.soundcloud.sets.infra.http.schemas import PublicSet
from src.shared.infra.http.catalogues import CatalogueHTTP
from src.shared.infra.soundcloud.identity import SoundCloudIdentity
from src.shared.media.errors import MediaSourceError


class SoundCloudSetCatalogue:
    _web = frozenset(
        {"soundcloud.com", "www.soundcloud.com", "m.soundcloud.com"}
    )
    _resolve = URL("https://api-v2.soundcloud.com/resolve")

    def __init__(
        self, http: CatalogueHTTP, identity: SoundCloudIdentity
    ) -> None:
        self.http = http
        self.identity = identity

    async def collection(self, url: str) -> SoundCloudSet:
        """Read all authoritative positions before selecting any recordings."""
        target = self._public_path(url, r"/[^/]+/sets/[^/]+/?")
        client_id = await self.identity.public_id()
        request = self._resolve.with_query(
            url=f"https://soundcloud.com{target}", client_id=client_id
        )
        data = await self.http.object(str(request))
        try:
            source = PublicSet.model_validate(data)
        except ValueError:
            raise MediaSourceError("incomplete_soundcloud_set") from None
        if (
            source.track_count != len(source.tracks)
            or self._public_path(source.permalink_url, r"/[^/]+/sets/[^/]+/?")
            != target
        ):
            raise MediaSourceError("incomplete_soundcloud_set")
        members = []
        for track in source.tracks:
            if track.permalink_url:
                path = self._public_path(
                    track.permalink_url, r"/[^/]+/[^/]+/?"
                )
                address = f"https://soundcloud.com{path}"
            else:
                address = f"https://api-v2.soundcloud.com/tracks/{track.id}"
            members.append(
                SoundCloudMember(
                    str(track.id),
                    address,
                    track.access in {"blocked", "preview"},
                )
            )
        return SoundCloudSet(source.title, tuple(members))

    @classmethod
    def _public_path(cls, url: str, pattern: str) -> str:
        target = URL(url)
        if (
            target.scheme != "https"
            or target.raw_host not in cls._web
            or target.user is not None
            or target.port != 443
            or not fullmatch(pattern, target.path)
        ):
            raise MediaSourceError("invalid_soundcloud_set_destination")
        return target.path.rstrip("/")
