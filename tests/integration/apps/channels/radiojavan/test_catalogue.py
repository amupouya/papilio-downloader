from collections.abc import Mapping
from urllib.parse import urlsplit

import pytest
from pydantic import SecretStr

from src.apps.channels.radiojavan.catalogue.app.queries.media import RadioJavan
from src.apps.channels.radiojavan.catalogue.infra.http.client import (
    RadioJavanCatalogue,
)
from src.shared.infra.http.catalogues import CatalogueHTTP
from src.shared.infra.http.links import PublicLinkExpander
from src.shared.media.errors import MediaSourceError

pytestmark = pytest.mark.integration

_TRACK = {
    "id": 1,
    "song": "First",
    "artist": "Artist",
    "hq_link": "https://media.radiojavan.com/original.mp3",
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
    links = PublicLinkExpander.__new__(PublicLinkExpander)
    service = RadioJavan(RadioJavanCatalogue(fixture, links))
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
