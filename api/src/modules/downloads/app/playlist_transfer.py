import asyncio
from pathlib import Path

from downloader_contracts.api import TransferProgress
from downloader_contracts.quality import DownloadProfile
from src.config.settings import Runtime
from src.modules.downloads.app.cached import CachedDownloads
from src.modules.downloads.domain.records import PlaylistInput
from src.modules.sources.interfaces import (
    ISourceTransfers,
    Progress,
    SourceFile,
    SourceMember,
)
from src.modules.storage.interfaces import IPlaylistArtifacts, StoredMember


class PlaylistTransfer:
    """Download a durable snapshot through source and storage ports."""

    def __init__(
        self,
        sources: ISourceTransfers,
        artifacts: IPlaylistArtifacts,
        config: Runtime,
        cache: CachedDownloads | None = None,
    ):
        self.sources, self.artifacts, self.config = sources, artifacts, config
        self.cache = cache

    async def download(
        self,
        id: str,
        token: str,
        playlist: PlaylistInput,
        progress: Progress,
        owner_id: int | None = None,
        profile: DownloadProfile = DownloadProfile.AUTO,
    ) -> tuple[SourceFile, tuple[StoredMember, ...]]:
        if len(playlist.urls) == 1:
            cached = (
                await self.cache.get(
                    owner_id,
                    id,
                    token,
                    playlist.urls[0],
                    progress,
                    **(
                        {"profile": profile}
                        if profile != DownloadProfile.AUTO
                        else {}
                    ),
                )
                if self.cache is not None and owner_id is not None
                else None
            )
            if cached is not None:
                file, _ = cached
            else:
                file = await self.sources.download(
                    id,
                    token,
                    playlist.urls[0],
                    progress,
                    **(
                        {"profile": profile}
                        if profile != DownloadProfile.AUTO
                        else {}
                    ),
                )
            if file.members:
                raise ValueError("nested_playlist_unsupported")
            if Path(file.filename).suffix.lower() not in {".mp3", ".mp4"}:
                raise ValueError("playlist_media_required")
            return file, ()
        total = 0
        stored: list[StoredMember] = []
        metadata: list[SourceMember] = []
        try:
            async with asyncio.timeout(self.config.transfer_seconds):
                for index, url in enumerate(playlist.urls):

                    async def checkpoint(snapshot: TransferProgress) -> bool:
                        size = total + snapshot.bytes
                        if size > self.config.max_bytes:
                            raise ValueError("too_large")
                        fraction = (snapshot.percent or 0) / 100
                        return await progress(
                            TransferProgress(
                                bytes=size,
                                percent=min(
                                    99,
                                    int(
                                        100
                                        * (index + fraction)
                                        / len(playlist.urls)
                                    ),
                                ),
                                basis="items",
                                completed_items=index,
                                total_items=len(playlist.urls),
                                title=playlist.title,
                            )
                        )

                    cached = (
                        await self.cache.get(
                            owner_id,
                            id,
                            token,
                            url,
                            checkpoint,
                            **(
                                {"profile": profile}
                                if profile != DownloadProfile.AUTO
                                else {}
                            ),
                        )
                        if self.cache is not None and owner_id is not None
                        else None
                    )
                    if cached is not None:
                        file, _ = cached
                    else:
                        file = await self.sources.download(
                            id,
                            token,
                            url,
                            checkpoint,
                            **(
                                {"profile": profile}
                                if profile != DownloadProfile.AUTO
                                else {}
                            ),
                        )
                    if file.members:
                        raise ValueError("nested_playlist_unsupported")
                    if Path(file.filename).suffix.lower() not in {
                        ".mp3",
                        ".mp4",
                    }:
                        raise ValueError("playlist_media_required")
                    if total + file.bytes > self.config.max_bytes:
                        raise ValueError("too_large")
                    stored.append(
                        await self.artifacts.stage(
                            id, token, index, file.filename, file.bytes
                        )
                    )
                    metadata.append(
                        SourceMember(
                            str(index),
                            file.filename,
                            file.bytes,
                            file.source_url,
                            file.media,
                        )
                    )
                    total += file.bytes
                    if not await progress(
                        TransferProgress(
                            bytes=total,
                            percent=int(
                                100 * (index + 1) / len(playlist.urls)
                            ),
                            basis="items",
                            completed_items=index + 1,
                            total_items=len(playlist.urls),
                            title=playlist.title,
                        )
                    ):
                        raise ValueError("cancelled")
        except TimeoutError:
            raise ValueError("transfer_failed") from None
        return SourceFile(
            total, playlist.title, members=tuple(metadata)
        ), tuple(stored)
