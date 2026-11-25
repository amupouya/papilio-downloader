from collections.abc import Mapping

import pytest
from yarl import URL

from src.apps.channels.soundcloud.sets.app.queries.members import (
    SoundCloudSets,
)
from src.apps.channels.soundcloud.sets.infra.http.catalogue import (
    SoundCloudSetCatalogue,
)
from src.shared.enums.media import MediaKind
from src.shared.infra.http.catalogues import CatalogueHTTP
from src.shared.infra.soundcloud.identity import SoundCloudIdentity
from src.shared.media.errors import MediaSourceError
from src.shared.media.metadata import MediaMetadata
from src.shared.media.results import MediaAsset, MediaCollection

pytestmark = pytest.mark.integration


@pytest.mark.parametrize("declared", [3, 4])
async def test_set_checks_count_and_reuses_track_contract_in_order(
    declared: int,
) -> None:
    opened: list[str] = []

    class PublicAPI(CatalogueHTTP):
        async def object(
            self, url: str, *, headers: Mapping[str, str] | None = None
        ) -> dict[str, object]:
            target = URL(url)
            assert target.raw_host == "api-v2.soundcloud.com"
            assert (
                target.query["url"]
                == "https://soundcloud.com/artist/sets/public"
            )
            assert target.query["client_id"] == "fixture"
            return {
                "kind": "playlist",
                "title": "Set title",
                "track_count": declared,
                "permalink_url": "https://soundcloud.com/artist/sets/public",
                "tracks": [
                    {
                        "id": 1,
                        "permalink_url": "https://soundcloud.com/artist/first",
                    },
                    {"id": 2},
                    {
                        "id": 1,
                        "permalink_url": "https://soundcloud.com/artist/first",
                    },
                ],
            }

    class Identity(SoundCloudIdentity):
        async def public_id(self) -> str:
            return "fixture"

    class Tracks:
        async def track(self, artist: str, slug: str) -> MediaCollection:
            return await self.from_url(
                f"https://soundcloud.com/{artist}/{slug}"
            )

        async def from_url(self, url: str) -> MediaCollection:
            opened.append(url)
            identity = "1" if url.endswith("/first") else "2"
            return MediaCollection(
                (
                    MediaAsset(
                        "https://media.sndcdn.com/full.mp3",
                        MediaKind.AUDIO,
                        "mp3",
                        metadata=MediaMetadata(source_id=identity),
                    ),
                )
            )

    http = PublicAPI.__new__(PublicAPI)
    sets = SoundCloudSets(
        SoundCloudSetCatalogue(http, Identity(http)), Tracks()
    )
    if declared != 3:
        with pytest.raises(
            MediaSourceError, match="incomplete_soundcloud_set"
        ):
            await sets.collection("artist", "public")
        assert not opened
    else:
        result = await sets.collection("artist", "public")
        assert [a.metadata.source_id for a in result.items] == ["1", "2", "1"]
        assert all(a.metadata.album == "Set title" for a in result.items)
        assert opened[1] == "https://api-v2.soundcloud.com/tracks/2"
