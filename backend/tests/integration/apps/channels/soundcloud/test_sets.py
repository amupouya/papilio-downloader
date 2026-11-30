from collections.abc import Mapping
from contextlib import aclosing

import pytest
from yarl import URL

from src.apps.channels.soundcloud.sets.app.services.members import (
    SoundCloudSets,
)
from src.apps.channels.soundcloud.sets.domain.models.members import (
    SoundCloudUnavailable,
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


@pytest.mark.parametrize("declared", [4, 5])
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
                    {"id": 2, "access": "preview"},
                    {"id": 3},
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
            identity = "1" if url.endswith("/first") else "3"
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
    async with aclosing(sets.collection("artist", "public")) as items:
        if declared != 4:
            with pytest.raises(
                MediaSourceError, match="incomplete_soundcloud_set"
            ):
                await anext(items)
            assert not opened
        else:
            first = await anext(items)
            assert first.kind is MediaKind.AUDIO
            assert first.metadata.source_id == "1"
            assert opened == ["https://soundcloud.com/artist/first"]
            assert await anext(items) == SoundCloudUnavailable(
                "soundcloud_track_restricted"
            )
            others = [item async for item in items]
            assert [
                a.metadata.source_id for a in others if a.kind == "audio"
            ] == ["3", "1"]
            assert first.metadata.album == "Set title"
            assert opened[1] == "https://api-v2.soundcloud.com/tracks/3"
