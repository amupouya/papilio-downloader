import asyncio
from urllib.parse import urlsplit

from downloader_contracts.api import TransferProgress
from src.config.settings import Runtime
from src.modules.source_auth.interfaces import ISourceSessions
from src.modules.sources.domain.artifacts import SourceFile
from src.modules.sources.domain.errors import TransferFailed
from src.modules.sources.domain.urls import validate_url
from src.modules.sources.interfaces import (
    DirectFileEngine,
    ExtractorEngine,
    MediaNormalizer,
    Progress,
    RemoteExtractorEngine,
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
    ):
        self.direct, self.extractor = direct, extractor
        self.normalizer, self.config = normalizer, config
        self.sessions, self.remote = sessions, remote

    def validate(self, url: str) -> str:
        return validate_url(url)

    async def download(
        self, id: str, token: str, url: str, progress: Progress
    ) -> SourceFile:
        try:
            async with asyncio.timeout(self.config.transfer_seconds):
                result = await self._download(id, token, url, progress)
                return result
        except TimeoutError:
            raise TransferFailed("transfer_failed") from None

    async def _download(
        self, id: str, token: str, url: str, progress: Progress
    ) -> SourceFile:
        self.validate(url)
        host = (urlsplit(url).hostname or "").lower().rstrip(".")
        platforms = (
            "youtube.com",
            "youtu.be",
            "instagram.com",
            "soundcloud.com",
            "spotify.com",
            "spotify.link",
        )
        engine = (
            self.extractor
            if any(
                host == name or host.endswith("." + name) for name in platforms
            )
            else self.direct
        )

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
        needs_youtube = any(
            host == platform or host.endswith("." + platform)
            for platform in (
                "youtube.com",
                "youtu.be",
                "spotify.com",
                "spotify.link",
            )
        )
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
            result = await self.direct.download(id, token, url, downloading)
        else:
            try:
                selected = self.extractor
                provider = (
                    "spotify"
                    if host
                    in {"open.spotify.com", "spotify.com", "spotify.link"}
                    else "youtube"
                )
                if (
                    needs_youtube
                    and self.config.source_engine_socket
                    and provider in self.config.source_engine_sources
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
        )
        if engine is self.direct:
            result = await self.normalizer.normalize(
                id, token, result, progress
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
        return result
