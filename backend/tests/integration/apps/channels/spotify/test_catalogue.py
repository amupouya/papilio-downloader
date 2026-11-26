from base64 import b64encode
from collections.abc import Mapping
from json import dumps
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


@pytest.mark.parametrize(
    ("total", "embed_mode"),
    [(2, "absent"), (3, "absent"), (3, "complete"), (3, "reordered")],
)
async def test_public_collection_never_returns_a_truncated_playlist(
    total: int,
    embed_mode: str,
) -> None:
    uri = f"spotify:playlist:{_ALBUM}"
    track = {
        "uri": f"spotify:track:{_TRACK['id']}",
        "name": "First",
        "artists": {"items": [{"profile": {"name": "Same artist"}}]},
        "duration": {"totalMilliseconds": 201000},
    }
    entity = {
        "uri": uri,
        "content": {
            "totalCount": total,
            "items": [
                {"itemV2": {"data": track}},
                {"itemV2": {"data": {**track, "name": "Second"}}},
            ],
        },
        "images": {"items": [{"sources": [{"url": _ARTWORK}]}]},
    }
    payload = b64encode(dumps({"entities": {"items": {uri: entity}}}).encode())

    class PublicCatalogueFixture(CatalogueHTTP):
        async def read(
            self,
            url: str,
            *,
            headers: Mapping[str, str] | None = None,
            max_bytes: int = 4 * 1024 * 1024,
        ) -> bytes:
            if url == f"https://open.spotify.com/embed/playlist/{_ALBUM}":
                if embed_mode == "absent":
                    return b"<html>incomplete embed</html>"
                row = {
                    "uri": track["uri"],
                    "title": "Third",
                    "subtitle": "Same artist",
                    "duration": 201000,
                }
                wrong = (
                    {**row, "uri": f"spotify:track:{_ALBUM}"}
                    if embed_mode == "reordered"
                    else row
                )
                entity = {
                    "type": "playlist",
                    "uri": uri,
                    "trackList": [wrong, row, row],
                }
                state = {
                    "props": {
                        "pageProps": {"state": {"data": {"entity": entity}}}
                    }
                }
                return (
                    b'<script id="__NEXT_DATA__">'
                    + dumps(state).encode()
                    + b"</script>"
                )
            assert url == f"https://open.spotify.com/playlist/{_ALBUM}"
            assert not headers
            return b'<script id="initialState">' + payload + b"</script>"

    http = PublicCatalogueFixture.__new__(PublicCatalogueFixture)
    catalogue = SpotifyCatalogue(SpotifyGateway(http))
    collection = catalogue.playlist(_ALBUM)
    if total != 2 and embed_mode != "complete":
        with pytest.raises(
            MediaSourceError, match="incomplete_spotify_collection"
        ):
            await anext(collection)
    else:
        result = [item async for item in collection]
        titles = ["First", "Second"]
        if embed_mode == "complete":
            titles.append("Third")
        assert [item.title for item in result] == titles
        assert [item.artwork_url for item in result] == [_ARTWORK] * total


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
