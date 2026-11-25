from collections.abc import AsyncGenerator
from contextlib import AsyncExitStack, asynccontextmanager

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
from src.shared.enums.media import MediaKind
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
            if (
                asset.manifest is ManifestFormat.DASH
                and asset.kind is MediaKind.VIDEO
                and asset.extension == "mp4"
                and (pair := MediaSelection.split_mp4(manifest.tracks))
            ):
                async with AsyncExitStack() as resources:
                    video, audio = [
                        await resources.enter_async_context(
                            self.streams.open(
                                track,
                                max_bytes=self.storage.max_file_size,
                                user_agent=asset.user_agent,
                            )
                        )
                        for track in pair
                    ]
                    chunks = await resources.enter_async_context(
                        self.muxer.open(
                            video, audio, max_bytes=self.storage.max_file_size
                        )
                    )
                    yield MediaBody(None, chunks)
                return
            tracks = manifest.tracks
            if (
                asset.manifest is ManifestFormat.DASH
                and asset.kind is MediaKind.AUDIO
                and asset.extension in {"m4a", "mp4"}
            ):
                tracks = tuple(
                    track
                    for track in tracks
                    if track.media_type == "audio/mp4"
                )
            track = MediaSelection.select_complete_track(tracks, asset.kind)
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
