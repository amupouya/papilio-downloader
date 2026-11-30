from collections.abc import AsyncGenerator
from contextlib import aclosing

from src.apps.core.downloader.download.app.interfaces.preparation import (
    IDownloadPreparation,
)
from src.apps.core.downloader.download.app.interfaces.storage import (
    IDownloadTransfer,
)
from src.apps.core.downloader.download.domain.models.files import DownloadItem
from src.apps.core.downloader.links.domain.models.events import LinkTarget
from src.apps.core.media.formats.domain.enums.format import OutputFormat
from src.apps.core.media.inspection.app.helper.files import MediaDescriptors
from src.shared.enums.media import MediaKind
from src.shared.media.errors import MediaSourceError


class DownloadPipeline:
    def __init__(
        self,
        preparation: IDownloadPreparation,
        transfer: IDownloadTransfer,
    ) -> None:
        self.preparation = preparation
        self.transfer = transfer

    async def store(
        self,
        target: LinkTarget,
        *,
        download_id: int | None = None,
        output_format: OutputFormat = OutputFormat.ORIGINAL,
    ) -> AsyncGenerator[DownloadItem]:
        """Select and store the requested media in source order.

        Args:
            target: Route already resolved by Links.
            download_id: Owning job when a queued upload is needed.
            output_format: Output selected at admission.
        Yields:
            Each committed file or a definite source failure at its position.
        Raises:
            LinkError: A redirect from the source is invalid.
            DownloadRouteError: No channel handles the resolved operation.
            MediaSourceError: The source selection is unavailable or empty.
            Exception: An infrastructure or storage failure aborted the run.
        """
        position = 0
        stream = (
            self.preparation.prepare(target)
            if output_format is OutputFormat.ORIGINAL
            else self.preparation.prepare(target, output_format=output_format)
        )
        async with aclosing(stream) as selection:
            async for item in selection:
                if output_format.audio_only and (
                    (
                        item.kind == "asset"
                        and item.asset.kind is MediaKind.PHOTO
                    )
                    or (
                        item.kind == "borrowed"
                        and MediaDescriptors.kind_for(
                            item.filename, item.mime_type
                        )
                        not in {MediaKind.AUDIO, MediaKind.VIDEO}
                    )
                ):
                    continue
                position += 1
                result = await self.transfer.store(
                    position,
                    item,
                    download_id=download_id,
                    output_format=output_format,
                )
                yield result
        if not position:
            reason = (
                "download_audio_unavailable"
                if output_format.audio_only
                else "empty_download_selection"
            )
            raise MediaSourceError(reason)
