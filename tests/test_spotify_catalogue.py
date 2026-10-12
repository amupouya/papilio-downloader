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
    "total,code", [(3, "incomplete_catalogue"), (51, "collection_unsupported")]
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
