from collections.abc import AsyncGenerator, AsyncIterator
from contextlib import aclosing

from papilio.core.config import StorageConfig

from src.apps.channels.ph.files.app.interfaces.sources import IFileSource
from src.apps.channels.ph.files.domain.results.sources import (
    RemoteFile,
)
from src.apps.channels.ph.pages.app.interfaces.extractors import IPageExtractor
from src.apps.channels.ph.pages.domain.results.media import PageReadFailure
from src.apps.core.downloader.download.domain.errors import DownloadRouteError
from src.apps.core.downloader.download.domain.results.selections import (
    BorrowedFile,
    DownloadMember,
    RedirectDownload,
    SelectedAsset,
    SourceSelection,
    UnavailableAsset,
)
from src.apps.core.downloader.links.domain.enums.operations import (
    LinkOperation,
)
from src.apps.core.downloader.links.domain.results.targets import LinkTarget
from src.apps.core.media.formats.domain.options import OutputFormat
from src.shared.enums.channels import DownloadChannel
from src.shared.enums.manifests import ManifestFormat
from src.shared.enums.media import MediaKind
from src.shared.infra.http.errors import PublicHTTPError
from src.shared.media.errors import MediaSourceError
from src.shared.media.results import MediaAsset, MediaBody


class PHDownloadSource:
    channel = DownloadChannel.PH

    def __init__(
        self, files: IFileSource, pages: IPageExtractor, storage: StorageConfig
    ) -> None:
        self.files = files
        self.pages = pages
        self.storage = storage

    async def select(
        self,
        target: LinkTarget,
        *,
        output_format: OutputFormat = OutputFormat.ORIGINAL,
    ) -> AsyncGenerator[SourceSelection]:
        """Yield a public file, manifest, page members or a redirect."""
        match target.operation:
            case LinkOperation.HLS | LinkOperation.DASH:
                yield self._manifest(
                    target.url, ManifestFormat(target.operation.value)
                )
            case LinkOperation.PROBE:
                async with aclosing(self._probe(target.url)) as items:
                    async for item in items:
                        yield item
            case _:
                raise DownloadRouteError("unsupported_download_operation")

    async def _probe(self, url: str) -> AsyncGenerator[SourceSelection]:
        try:
            async with self.files.open(
                url, max_bytes=self.storage.max_file_size
            ) as source:
                if source.kind == "file":
                    yield self._file(source)
                    return
        except PublicHTTPError as error:
            raise MediaSourceError(error.code.value) from None
        match source.kind:
            case "redirect":
                yield RedirectDownload(source.url)
            case "manifest":
                yield self._manifest(source.url, source.format)
            case "page":
                async with aclosing(self._page(source.url)) as items:
                    async for item in items:
                        yield item

    async def _page(self, url: str) -> AsyncGenerator[DownloadMember]:
        references = await self.pages.extract(url)
        if isinstance(references, PageReadFailure):
            raise MediaSourceError(references.code)
        if not references:
            raise MediaSourceError("no_public_media")
        for reference in references:
            if reference.manifest_format is not None:
                yield self._manifest(
                    reference.url,
                    reference.manifest_format,
                    reference.media_type,
                )
                continue
            try:
                async with self.files.open(
                    reference.url, max_bytes=self.storage.max_file_size
                ) as source:
                    if source.kind == "file":
                        yield self._file(source)
                        continue
                if source.kind == "manifest":
                    yield self._manifest(
                        source.url, source.format, reference.media_type
                    )
                else:
                    yield UnavailableAsset("page_reference_not_media")
            except PublicHTTPError as error:
                yield UnavailableAsset(error.code.value)

    @classmethod
    def _file(cls, source: RemoteFile) -> BorrowedFile:
        body = MediaBody(source.size_bytes, cls._chunks(source.chunks))
        return BorrowedFile(source.filename, source.media_type, body)

    @staticmethod
    async def _chunks(chunks: AsyncIterator[bytes]) -> AsyncIterator[bytes]:
        try:
            async for chunk in chunks:
                yield chunk
        except PublicHTTPError as error:
            raise MediaSourceError(error.code.value) from None

    @staticmethod
    def _manifest(
        url: str, format: ManifestFormat, media_type: str | None = None
    ) -> SelectedAsset:
        audio = bool(media_type and media_type.startswith("audio/"))
        kind = MediaKind.AUDIO if audio else MediaKind.VIDEO
        extension = (
            "ts" if format is ManifestFormat.HLS else "m4a" if audio else "mp4"
        )
        return SelectedAsset(MediaAsset(url, kind, extension, manifest=format))
