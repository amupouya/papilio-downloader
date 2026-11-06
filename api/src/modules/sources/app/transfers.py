import asyncio
from dataclasses import replace

from downloader_contracts.api import TransferProgress
from downloader_contracts.media import MediaMetadata
from downloader_contracts.quality import DownloadProfile
from src.config.settings import Runtime
from src.modules.source_auth.interfaces import ISourceSessions
from src.modules.sources.domain.artifacts import SourceFile
from src.modules.sources.domain.errors import (
    ExtractionRequired,
    TransferFailed,
)
from src.modules.sources.domain.identities import canonical_download_url
from src.modules.sources.domain.platforms import source_platform
from src.modules.sources.domain.sharing import public_candidate
from src.modules.sources.domain.urls import validate_url
from src.modules.sources.interfaces import (
    DirectFileEngine,
    ExtractorEngine,
    IHeavySourceWork,
    MediaNormalizer,
    Progress,
    RemoteExtractorEngine,
    UnknownExtractorEngine,
)


class SourceTransfers:
    def __init__(
        self,
        direct: DirectFileEngine,
        extractor: ExtractorEngine,
        normalizer: MediaNormalizer,
        config: Runtime,
        sessions: ISourceSessions | None = None,
        remote: RemoteExtractorEngine | None = None,
        unknown: UnknownExtractorEngine | None = None,
        heavy: IHeavySourceWork | None = None,
    ):
        self.direct, self.extractor = direct, extractor
        self.normalizer, self.config = normalizer, config
        self.sessions, self.remote = sessions, remote
        self.unknown, self.heavy = unknown, heavy

    def validate(self, url: str) -> str:
        return validate_url(url)

    def source(self, url: str) -> str:
        return source_platform(url) or "other"

    async def _unknown_page(
        self,
        id: str,
        token: str,
        url: str,
        progress: Progress,
        profile: DownloadProfile,
    ) -> SourceFile:
        async def extract(engine: ExtractorEngine) -> SourceFile:
            if profile == DownloadProfile.AUTO:
                return await engine.download(id, token, url, progress)
            return await engine.download(
                id, token, url, progress, profile=profile
            )

        if self.config.unknown_engine_socket is not None:
            if self.unknown is None or self.heavy is None:
                raise TransferFailed("source_engine_unavailable")
            # The existing application heavy slot covers the remote operation
            # and stream. Moving work off-process must not increase admission.
            async with self.heavy.heavy_slots:
                return await extract(self.unknown)
        return await extract(self.extractor)

    async def download(
        self,
        id: str,
        token: str,
        url: str,
        progress: Progress,
        profile: DownloadProfile = DownloadProfile.AUTO,
    ) -> SourceFile:
        try:
            async with asyncio.timeout(self.config.transfer_seconds):
                result = await self._download(
                    id, token, url, progress, DownloadProfile(profile)
                )
                return result
        except TimeoutError:
            raise TransferFailed("transfer_failed") from None

    async def _download(
        self,
        id: str,
        token: str,
        url: str,
        progress: Progress,
        profile: DownloadProfile = DownloadProfile.AUTO,
    ) -> SourceFile:
        self.validate(url)
        url = canonical_download_url(url)
        platform = source_platform(url)
        engine = self.extractor if platform is not None else self.direct

        async def downloading(snapshot: TransferProgress) -> bool:
            held = snapshot.model_copy(
                update={
                    "percent": min(99, snapshot.percent)
                    if snapshot.percent is not None
                    else None,
                    "completed_items": 0,
                }
            )
            continuing = await progress(held)
            return continuing

        credential = None
        needs_youtube = platform in {"youtube", "spotify"}
        if (
            engine is self.extractor
            and needs_youtube
            and self.config.youtube_account
        ):
            if self.sessions is None:
                raise TransferFailed("source_auth_unavailable")
            try:
                credential = await self.sessions.checkout(
                    "youtube", self.config.youtube_account
                )
            except ValueError:
                raise TransferFailed("source_auth_unavailable") from None
        if engine is self.direct:
            try:
                result = await self.direct.download(
                    id, token, url, downloading
                )
            except TransferFailed as error:
                if str(error) != "direct_link_required":
                    raise
                if (
                    isinstance(error, ExtractionRequired)
                    and error.resolved_url != url
                    and source_platform(error.resolved_url) is not None
                ):
                    # Resolve through the same guarded routing/authentication
                    # path. The unknown original input remains owner-scoped.
                    resolved = await self._download(
                        id, token, error.resolved_url, progress, profile
                    )
                    return replace(resolved, public=False)
                # Only a non-file response starts page extraction. Security,
                # integrity and uncertain outcomes never trigger another path.
                extraction_url = (
                    error.resolved_url
                    if isinstance(error, ExtractionRequired)
                    else url
                )
                self.validate(extraction_url)
                engine = self.extractor
                result = await self._unknown_page(
                    id, token, extraction_url, progress, profile
                )
        else:
            try:
                selected = self.extractor
                if (
                    needs_youtube
                    and self.config.source_engine_socket
                    and platform in self.config.source_engine_sources
                ):
                    if self.remote is None:
                        raise TransferFailed("source_engine_unavailable")
                    selected = self.remote
                result = await selected.download(
                    id,
                    token,
                    url,
                    progress,
                    credential.cookies if credential is not None else None,
                    **(
                        {"profile": profile}
                        if profile != DownloadProfile.AUTO
                        else {}
                    ),
                )
            except ValueError as error:
                if str(error) == "login_required" and credential is not None:
                    assert self.sessions is not None
                    await self.sessions.request_check(credential)
                raise
        if credential is not None and result.renewed_cookies is not None:
            assert self.sessions is not None
            try:
                await self.sessions.renewed(credential, result.renewed_cookies)
            except (ValueError, OSError):
                await self.sessions.request_check(credential)
        result = SourceFile(
            result.bytes,
            result.filename,
            result.source_url,
            members=result.members,
            media=result.media,
        )
        if engine is self.direct:
            result = await self.normalizer.normalize(
                id,
                token,
                result,
                progress,
                **(
                    {"profile": profile}
                    if profile != DownloadProfile.AUTO
                    else {}
                ),
            )
            continuing = await progress(
                TransferProgress(
                    bytes=result.bytes,
                    percent=100,
                    basis="bytes",
                    completed_items=1,
                    total_items=1,
                )
            )
            if not continuing:
                raise TransferFailed("cancelled")
        if profile.audio_only:
            names = [member.filename for member in result.members] or [
                result.filename
            ]
            if any(not name.lower().endswith(".mp3") for name in names):
                raise TransferFailed("unsupported_source")
        return replace(
            result,
            public=credential is None
            and public_candidate(url, bool(self.config.youtube_account)),
            media=result.media
            or MediaMetadata(
                provider=platform or "other", title=result.filename
            ),
        )
