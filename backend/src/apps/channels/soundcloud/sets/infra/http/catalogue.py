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
    _api = URL("https://api-v2.soundcloud.com")
    _set_path = r"/[^/]+/sets/[^/]+/?"

    def __init__(
        self, http: CatalogueHTTP, identity: SoundCloudIdentity
    ) -> None:
        self.http = http
        self.identity = identity

    async def collection(self, url: str) -> SoundCloudSet:
        """Read all authoritative positions before selecting any recordings."""
        target = URL(url, encoded=True)
        identity = None
        permalink = None
        if (
            target.raw_host == self._api.raw_host
            and target.scheme == "https"
            and target.port == 443
            and target.raw_user is None
            and target.raw_password is None
            and (
                match := fullmatch(
                    r"/playlists/([1-9][0-9]{0,19})/?", target.raw_path
                )
            )
        ):
            identity = int(match[1])
            request = self._api / "playlists" / match[1]
        else:
            permalink = self._public_path(url, self._set_path)
            request = (self._api / "resolve").with_query(
                url=f"https://soundcloud.com{permalink}"
            )
        client_id = await self.identity.public_id()
        request = request.update_query(client_id=client_id)
        data = await self.http.object(str(request))
        try:
            source = PublicSet.model_validate(data)
        except ValueError:
            raise MediaSourceError("incomplete_soundcloud_set") from None
        source_path = self._public_path(source.permalink_url, self._set_path)
        matches_source = (
            source.id == identity
            if identity is not None
            else source_path == permalink
        )
        if source.track_count != len(source.tracks) or not matches_source:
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
