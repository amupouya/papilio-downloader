from collections.abc import Mapping
from json import dumps
from urllib.parse import urlsplit

import pytest
from pydantic import SecretStr

from src.apps.channels.radiojavan.playlists.app.services.members import (
    RadioJavanPlaylists,
)
from src.apps.channels.radiojavan.playlists.infra.http.client import (
    RadioJavanPlaylistCatalogue,
)
from src.shared.infra.http.catalogues import CatalogueHTTP
from src.shared.media.errors import MediaSourceError

pytestmark = pytest.mark.integration

_TRACK = {
    "id": 1,
    "song": "First",
    "artist": "Artist",
    "hq_link": "https://media.radiojavan.com/original.mp3",
    "hq_hls": "https://media.radiojavan.com/original.mp3",
    "plays": 123,
}


@pytest.mark.parametrize("incomplete", [False, True])
async def test_playlist_resolves_items_in_order_with_one_provider_call(
    incomplete: bool,
) -> None:
    calls: list[str] = []

    class CatalogueFixture(CatalogueHTTP):
        async def object(
            self, url: str, *, headers: Mapping[str, str] | None = None
        ) -> dict[str, object]:
            assert headers is not None
            assert headers["x-api-key"] == "testonly"
            assert urlsplit(url).hostname == "play.radiojavan.com"
            calls.append(urlsplit(url).path)
            return {
                "id": "sample",
                "total": 4 if incomplete else 3,
                "items": [_TRACK, {**_TRACK, "song": "Second"}, _TRACK],
            }

    fixture = CatalogueFixture.__new__(CatalogueFixture)
    service = RadioJavanPlaylists(RadioJavanPlaylistCatalogue(fixture))
    if incomplete:
        with pytest.raises(MediaSourceError, match="incomplete_radiojavan"):
            await service.playlist("sample", SecretStr("testonly"))
    else:
        playlist = await service.playlist("sample", SecretStr("testonly"))
        assert [item.title for item in playlist.items] == [
            "First",
            "Second",
            "First",
        ]
    assert calls == ["/api/p/mp3_playlist_with_items"]


@pytest.mark.parametrize("members", [2, 133])
async def test_public_playlist_preserves_media_order_without_a_key(
    members: int,
) -> None:
    class PublicCatalogue(CatalogueHTTP):
        async def read(
            self,
            url: str,
            *,
            headers: Mapping[str, str] | None = None,
            max_bytes: int = 4 * 1024 * 1024,
        ) -> bytes:
            assert (
                url == "https://www.radiojavan.com/api2/mp3_playlist?id=sample"
            )
            assert not headers or "x-api-key" not in headers
            return dumps(
                [
                    {**_TRACK, "id": index, "song": f"Track {index}"}
                    for index in range(1, members + 1)
                ]
            ).encode()

    http = PublicCatalogue.__new__(PublicCatalogue)
    service = RadioJavanPlaylists(RadioJavanPlaylistCatalogue(http))
    result = await service.playlist("sample")
    assert [asset.title for asset in result.items] == [
        f"Track {index}" for index in range(1, members + 1)
    ]
    assert all(
        a.manifest is None and a.metadata.views == 123 for a in result.items
    )


@pytest.mark.parametrize("count", [250, 251])
async def test_public_video_playlist_reads_the_member_feed(count: int) -> None:
    class PublicCatalogue(CatalogueHTTP):
        async def read(
            self,
            url: str,
            *,
            headers: Mapping[str, str] | None = None,
            max_bytes: int = 4 * 1024 * 1024,
        ) -> bytes:
            assert url == (
                "https://www.radiojavan.com/api2/"
                "video_playlist_with_items?id=sample"
            )
            assert headers is None
            return dumps(
                {
                    "id": "sample",
                    "count": count,
                    "items_count": 250,
                    "items": [
                        {
                            "id": index,
                            "title": f"Video {index}",
                            "link": f"https://media.radiojavan.com/{index}.mp4",
                        }
                        for index in range(250)
                        if index
                    ]
                    + [
                        {
                            "id": 250,
                            "link": "https://media.radiojavan.com/250.mp4",
                        }
                    ],
                }
            ).encode()

    http = PublicCatalogue.__new__(PublicCatalogue)
    service = RadioJavanPlaylists(RadioJavanPlaylistCatalogue(http))
    if count == 250:
        result = await service.video_playlist("sample")
        assert [asset.metadata.source_id for asset in result.items] == [
            str(index) for index in range(1, 251)
        ]
    else:
        with pytest.raises(MediaSourceError, match="incomplete_radiojavan"):
            await service.video_playlist("sample")
