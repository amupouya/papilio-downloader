import pytest

from src.apps.channels.soundcloud.tracks.infra.catalogues.media import (
    SoundCloudCatalogue,
)
from src.shared.enums.manifests import ManifestFormat
from src.shared.enums.media import MediaKind
from src.shared.infra.extraction.process import ExtractorProcess
from src.shared.infra.media.catalogues import NativeCatalogue
from src.shared.infra.ytdlp.client import YTDLP
from src.shared.infra.ytdlp.schemas import ExtractionRequest

pytestmark = pytest.mark.unit


async def test_catalogue_accepts_soundclouds_aac_hls_playback_host() -> None:
    url = "https://playback.media-streaming.soundcloud.cloud/track/aac/playlist.m3u8"

    class OriginalAudio(YTDLP):
        async def extract(
            self, request: ExtractionRequest
        ) -> dict[str, object]:
            assert request.extractor == "Soundcloud"
            return {
                "url": url,
                "ext": "m4a",
                "protocol": "m3u8_native",
                "acodec": "aac",
                "vcodec": "none",
            }

    catalogue = SoundCloudCatalogue(
        NativeCatalogue(OriginalAudio(ExtractorProcess()))
    )
    selection = await catalogue.track(
        "https://soundcloud.com/artist/recording"
    )
    (track,) = selection.items
    assert track.kind is MediaKind.AUDIO
    assert track.manifest is ManifestFormat.HLS
    assert track.url == url
