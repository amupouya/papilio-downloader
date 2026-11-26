from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager

from papilio.core.config import StorageConfig

from src.apps.core.downloader.media.app.interfaces.downloads import (
    IDirectMedia,
)
from src.apps.core.downloader.media.app.interfaces.manifests import (
    IManifestTransfer,
    ITrackMuxer,
)
from src.apps.core.downloader.media.domain.errors import ManifestError
from src.apps.core.downloader.media.domain.selection import MediaSelection
from src.shared.enums.manifests import ManifestFormat
from src.shared.infra.http.errors import PublicHTTPError
from src.shared.media.errors import MediaSourceError
from src.shared.media.results import MediaAsset, MediaBody


class DownloaderMedia:
    def __init__(
        self,
        files: IDirectMedia,
        streams: IManifestTransfer,
        storage: StorageConfig,
        muxer: ITrackMuxer,
    ) -> None:
        self.files = files
        self.streams = streams
        self.storage = storage
        self.muxer = muxer

    @asynccontextmanager
    async def open(self, asset: MediaAsset) -> AsyncGenerator[MediaBody]:
        """Stream complete media, copying split MP4 tracks into one file."""
        try:
            if asset.manifest is None:
                async with self.files.open(asset) as body:
                    yield body
                return

            manifest = await self.streams.inspect(
                asset.url, kind=asset.manifest, user_agent=asset.user_agent
            )
            if manifest.variants and asset.manifest is ManifestFormat.HLS:
                url = MediaSelection.select_hls_variant(
                    manifest.variants, asset.kind
                )
                manifest = await self.streams.inspect(
                    url, kind=ManifestFormat.HLS, user_agent=asset.user_agent
                )
            if pair := MediaSelection.split_mp4(asset, manifest.tracks):
                video_track, audio_track = pair
                max_bytes = self.storage.max_file_size
                async with (
                    self.streams.open(
                        video_track,
                        max_bytes=max_bytes,
                        user_agent=asset.user_agent,
                    ) as video,
                    self.streams.open(
                        audio_track,
                        max_bytes=max_bytes,
                        user_agent=asset.user_agent,
                    ) as audio,
                    self.muxer.open(
                        video, audio, max_bytes=max_bytes
                    ) as chunks,
                ):
                    yield MediaBody(None, chunks)
            else:
                track = MediaSelection.complete_track(asset, manifest.tracks)
                async with self.streams.open(
                    track,
                    max_bytes=self.storage.max_file_size,
                    user_agent=asset.user_agent,
                ) as chunks:
                    yield MediaBody(None, chunks)
        except ManifestError as error:
            raise MediaSourceError(str(error)) from None
        except PublicHTTPError as error:
            raise MediaSourceError(error.code.value) from None
