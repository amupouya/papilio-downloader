from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager

from papilio.core.config import StorageConfig

from src.apps.channels.media.app.interfaces.downloads import IDirectMedia
from src.apps.channels.media.domain.selection import (
    require_complete_track,
    select_hls_variant,
)
from src.apps.channels.ph.streams.app.interfaces.transfers import (
    IManifestTransfer,
)
from src.apps.channels.ph.streams.domain.errors import ManifestError
from src.shared.enums.manifests import ManifestFormat
from src.shared.infra.http.errors import PublicHTTPError
from src.shared.media.errors import MediaSourceError
from src.shared.media.results import MediaAsset, MediaBody


class ChannelMedia:
    def __init__(
        self,
        files: IDirectMedia,
        streams: IManifestTransfer,
        storage: StorageConfig,
    ) -> None:
        self.files = files
        self.streams = streams
        self.storage = storage

    @asynccontextmanager
    async def open(self, asset: MediaAsset) -> AsyncGenerator[MediaBody]:
        """Stream a direct file or a single complete manifest track."""
        try:
            if asset.manifest is None:
                async with self.files.open(asset) as body:
                    yield body
                return

            manifest = await self.streams.inspect(
                asset.url, kind=asset.manifest, user_agent=asset.user_agent
            )
            if manifest.variants and asset.manifest is ManifestFormat.HLS:
                url = select_hls_variant(manifest.variants, asset.kind)
                manifest = await self.streams.inspect(
                    url, kind=ManifestFormat.HLS, user_agent=asset.user_agent
                )
            track = require_complete_track(manifest.tracks)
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
