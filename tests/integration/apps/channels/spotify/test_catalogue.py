from collections.abc import Mapping
from urllib.parse import urlsplit

import pytest
from pydantic import SecretStr

from src.apps.channels.spotify.catalogue.app.queries.records import (
    SpotifyCatalogue,
)
from src.apps.channels.spotify.catalogue.infra.http.client import (
    SpotifyGateway,
)
from src.shared.infra.http.catalogues import CatalogueHTTP
from src.shared.media.errors import MediaSourceError

pytestmark = pytest.mark.integration
_ALBUM = "1TxugxG4Kf7ooZM8BcV9gq"
_PATH = f"/v1/albums/{_ALBUM}"
_TRACK = {
    "id": "6qYkmqFsXbj8CQjAdbYz07",
    "name": "Full track",
    "duration_ms": 201000,
    "artists": [{"name": "Original artist"}],
}
_ARTWORK = "https://i.scdn.co/image/original"


@pytest.mark.parametrize("unsafe", [False, True])
async def test_album_has_original_cover_on_every_ordered_position(
    unsafe: bool,
) -> None:
    calls: list[str] = []

    class CatalogueFixture(CatalogueHTTP):
        async def object(
            self, url: str, *, headers: Mapping[str, str] | None = None
        ) -> dict[str, object]:
            assert headers == {"Authorization": "Bearer test-token"}
            absolute = urlsplit(url)
            assert absolute.hostname == "api.spotify.com"
            path = absolute.path
            calls.append(path)
            if path == _PATH:
                if unsafe:
                    following = "https://not-spotify.example" + path
                else:
                    following = f"https://api.spotify.com{path}/tracks"
                return {
                    "id": _ALBUM,
                    "images": [{"url": _ARTWORK, "width": 640}],
                    "tracks": {
                        "items": [_TRACK, {**_TRACK, "name": "Side B"}],
                        "next": following,
                        "total": 3,
                    },
                }
            return {"items": [_TRACK], "next": None, "total": 3}

    fixture = CatalogueFixture.__new__(CatalogueFixture)
    spotify = SpotifyCatalogue(SpotifyGateway(fixture))
    result = spotify.album(_ALBUM, SecretStr("test-token"))
    if unsafe:
        with pytest.raises(MediaSourceError, match="unsafe_spotify_cursor"):
            _ = [track async for track in result]
        assert calls == [_PATH]
    else:
        tracks = [track async for track in result]
        assert [track.title for track in tracks] == [
            "Full track",
            "Side B",
            "Full track",
        ]
        assert [track.artwork_url for track in tracks] == [_ARTWORK] * 3
        assert calls == [_PATH, _PATH + "/tracks"]
