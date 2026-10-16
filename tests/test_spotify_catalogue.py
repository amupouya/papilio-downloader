import base64
import json
from unittest.mock import AsyncMock
from uuid import uuid4

import pytest

from downloader_bot.presentation import delivery_caption, job_screen
from downloader_contracts.api import DeliveryRequest, JobView
from src.config.settings import Runtime
from src.modules.sources.app.transfers import SourceTransfers
from src.modules.sources.domain.artifacts import SourceFile
from src.modules.sources.infra.spotify import SpotifyCatalogue

ID = "a" * 22


def playlist_page(names, total=None):
    rows = [
        {
            "itemV2": {
                "data": {
                    "__typename": "Track",
                    "uri": "spotify:track:" + "b" * 22,
                    "name": name,
                    "duration": {"totalMilliseconds": 120000},
                    "artists": {"items": [{"profile": {"name": "Artist"}}]},
                }
            }
        }
        for name in names
    ]
    state = {
        "entities": {
            "items": {
                "spotify:playlist:" + ID: {
                    "name": "Ordered playlist",
                    "content": {
                        "items": rows,
                        "totalCount": len(rows) if total is None else total,
                    },
                }
            }
        }
    }
    encoded = base64.b64encode(json.dumps(state).encode())
    return (
        b'<script id="initialState" type="text/plain">'
        + encoded
        + b"</script>"
    )


class Response:
    def __init__(self, data):
        self.data = data

    def __enter__(self):
        return self

    def __exit__(self, *args):
        pass

    def read(self, n):
        return self.data[:n]


class Client(Response):
    def urlopen(self, url):
        if isinstance(url, str) and "/embed/playlist/" in url:
            return Response(b"<html>no complete embedded catalogue</html>")
        assert url.url == "https://open.spotify.com/playlist/" + ID
        assert url.headers["User-Agent"] == "Python-urllib/3.13"
        return self


def test_playlist_catalogue_preserves_all_positions_and_duplicate_tracks():
    cat = SpotifyCatalogue(
        lambda: Client(playlist_page(["Second", "First", "Second"]))
    )
    collection = cat.collection("https://open.spotify.com/playlist/" + ID)
    assert [t.title for t in collection.tracks] == [
        "Second",
        "First",
        "Second",
    ]
    assert all(
        t.duration == 120 and t.artists == ("Artist",)
        for t in collection.tracks
    )


@pytest.mark.parametrize(
    "total,code", [(3, "incomplete_catalogue"), (51, "incomplete_catalogue")]
)
def test_truncated_and_oversized_playlists_fail_instead_of_silently_shortening(
    total, code
):
    cat = SpotifyCatalogue(
        lambda: Client(playlist_page(["One", "Two"], total))
    )
    with pytest.raises(ValueError, match=code):
        cat.collection("https://open.spotify.com/playlist/" + ID)


async def test_spotify_runs_on_server_even_when_youtube_helper_is_configured(
    tmp_path,
):
    process, remote = AsyncMock(), AsyncMock()
    process.download.return_value = SourceFile(123, "Artist - Track.mp3")
    sources = SourceTransfers(
        AsyncMock(),
        process,
        process,
        Runtime(
            service_key="x" * 32,
            artifact_root=tmp_path,
            source_engine_socket=tmp_path / "engine.sock",
        ),
        remote=remote,
    )
    await sources.download(
        str(uuid4()),
        str(uuid4()),
        "https://open.spotify.com/track/" + ID,
        AsyncMock(return_value=True),
    )
    process.download.assert_awaited_once()
    remote.download.assert_not_awaited()


def test_spotify_delivery_does_not_add_explanatory_source_text():
    source = "https://soundcloud.com/artist/track"
    request = DeliveryRequest(
        id=uuid4(),
        token=uuid4(),
        owner_id=123,
        filename="Artist - Track.mp3",
        bytes=123,
        source_url=source,
    )
    caption = delivery_caption(request)
    assert source not in caption and "مرتبط" not in caption
    screen = job_screen(
        JobView(
            id=request.id,
            status="completed",
            filename=request.filename,
            source_url=source,
        )
    )
    assert source not in screen.text and "مرتبط" not in screen.text


def album_page(positions, total=None, next_offset=None):
    rows = [
        {
            "track": {
                "__typename": "Track",
                "uri": "spotify:track:" + "b" * 22,
                "name": name,
                "duration": {"totalMilliseconds": 232620},
                "artists": {"items": [{"profile": {"name": "Farshad"}}]},
                "discNumber": disc,
                "trackNumber": number,
                "previews": {
                    "audioPreviews": {
                        "items": [{"url": "https://example.com/preview.mp3"}]
                    }
                },
            }
        }
        for disc, number, name in positions
    ]
    state = {
        "entities": {
            "items": {
                "spotify:album:" + ID: {
                    "name": "Album",
                    "tracksV2": {
                        "items": rows,
                        "totalCount": len(rows) if total is None else total,
                        "pagingInfo": {"offset": 0, "nextOffset": next_offset},
                    },
                }
            }
        }
    }
    return (
        b'<script id="initialState">'
        + base64.b64encode(json.dumps(state).encode())
        + b"</script>"
    )


class AlbumClient(Response):
    def urlopen(self, url):
        assert url.url == "https://open.spotify.com/album/" + ID
        return self


def test_album_catalogue_uses_full_metadata_in_disc_and_track_order():
    cat = SpotifyCatalogue(
        lambda: AlbumClient(
            album_page(
                [
                    (2, 1, "Third"),
                    (1, 2, "Second"),
                    (1, 1, "First"),
                ]
            )
        )
    )
    result = cat.collection("https://open.spotify.com/intl-fa/album/" + ID)
    assert [t.title for t in result.tracks] == ["First", "Second", "Third"]
    assert all(
        t.duration == 232.62 and t.artists == ("Farshad",)
        for t in result.tracks
    )


@pytest.mark.parametrize(
    "positions,total,next_offset,code",
    [
        ([(1, 1, "A")], 2, None, "incomplete_catalogue"),
        ([(1, 1, "A")], 51, None, "incomplete_catalogue"),
        ([(1, 1, "A")], 1, 1, "incomplete_catalogue"),
        ([(1, 1, "A"), (1, 1, "B")], 2, None, "incomplete_catalogue"),
        ([(1, 2, "A")], 1, None, "incomplete_catalogue"),
    ],
)
def test_album_rejects_incomplete_and_duplicate_positions(
    positions, total, next_offset, code
):
    cat = SpotifyCatalogue(
        lambda: AlbumClient(album_page(positions, total, next_offset))
    )
    with pytest.raises(ValueError, match=code):
        cat.collection("https://open.spotify.com/album/" + ID)


def test_complete_large_playlist_has_no_fifty_member_cap():
    names = [str(i) for i in range(151)]
    cat = SpotifyCatalogue(lambda: Client(playlist_page(names)))
    result = cat.collection("https://open.spotify.com/playlist/" + ID)
    assert [t.title for t in result.tracks] == names
    assert all(
        t.url == "https://open.spotify.com/track/" + "b" * 22
        for t in result.tracks
    )


def test_embed_visual_identity_cover_is_preserved_with_max_dimensions():
    entity = {
        "visualIdentity": {
            "image": [
                {
                    "url": "https://i.scdn.co/image/small",
                    "maxWidth": 64,
                    "maxHeight": 64,
                },
                {
                    "url": "https://i.scdn.co/image/original",
                    "maxWidth": 640,
                    "maxHeight": 640,
                },
            ]
        }
    }
    assert (
        SpotifyCatalogue.artwork(entity) == "https://i.scdn.co/image/original"
    )
    assert SpotifyCatalogue.artwork({"visualIdentity": None}) is None
    assert SpotifyCatalogue.artwork({"coverArt": "invalid"}) is None


def embed_playlist(names):
    entity = {
        "type": "playlist",
        "uri": "spotify:playlist:" + ID,
        "name": "Ordered playlist",
        "trackList": [
            dict(
                uri="spotify:track:" + "b" * 22,
                title=name,
                subtitle="Artist",
                duration=120000,
                entityType="track",
            )
            for name in names
        ],
    }
    return (
        b'<script id="__NEXT_DATA__">'
        + json.dumps(
            {"props": {"pageProps": {"state": {"data": {"entity": entity}}}}}
        ).encode()
        + b"</script>"
    )


class PagedClient(Client):
    def __init__(self, names, embedded):
        super().__init__(playlist_page(names[:30], len(names)))
        self.embedded = embedded

    def urlopen(self, request):
        if isinstance(request, str) and "/embed/playlist/" in request:
            return Response(self.embedded)
        return super().urlopen(request)


def test_partial_web_catalogue_uses_complete_embed_without_losing_members():
    names = [str(i) for i in range(50)]
    cat = SpotifyCatalogue(lambda: PagedClient(names, embed_playlist(names)))
    result = cat.collection("https://open.spotify.com/playlist/" + ID)
    assert [x.title for x in result.tracks] == names


def test_incomplete_embed_still_rejects_instead_of_sending_only_thirty():
    names = [str(i) for i in range(50)]
    cat = SpotifyCatalogue(
        lambda: PagedClient(names, embed_playlist(names[:30]))
    )
    with pytest.raises(ValueError, match="incomplete_catalogue"):
        cat.collection("https://open.spotify.com/playlist/" + ID)


@pytest.mark.parametrize(
    "before,after",
    [
        ("spotify:playlist:" + ID, "spotify:playlist:" + "c" * 22),
        ("spotify:track:" + "b" * 22, "spotify:track:" + "c" * 22),
    ],
)
def test_embed_for_another_snapshot_is_never_used(before, after):
    names = [str(i) for i in range(50)]
    body = embed_playlist(names).replace(before.encode(), after.encode())
    cat = SpotifyCatalogue(lambda: PagedClient(names, body))
    with pytest.raises(ValueError, match="incomplete_catalogue"):
        cat.collection("https://open.spotify.com/playlist/" + ID)
