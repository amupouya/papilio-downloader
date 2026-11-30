from asyncio import timeout
from contextlib import aclosing

from papilio.core.config import StorageConfig

from src.apps.core.downloader.download.app.interfaces.preparation import (
    IDownloadPreparation,
)
from src.apps.core.downloader.download.domain.errors import DownloadRouteError
from src.apps.core.downloader.download.domain.models.formats import (
    DownloadFormatInspection,
)
from src.apps.core.downloader.links.app.interfaces.links import (
    ILinkInspectionService,
)
from src.apps.core.downloader.links.domain.enums.operations import (
    LinkOperation,
)
from src.apps.core.downloader.links.domain.errors import LinkError
from src.apps.core.downloader.links.domain.formats import FormatChoices
from src.apps.core.downloader.links.domain.models.events import LinkTarget
from src.apps.core.media.formats.domain.enums.format import OutputFormat
from src.settings.config import DownloadRoutingConfig
from src.shared.enums.channels import DownloadChannel
from src.shared.enums.media import MediaKind
from src.shared.media.errors import MediaSourceError
from src.shared.media.results import MediaAsset


class DownloadFormatService:
    _collections = frozenset(
        {
            LinkOperation.ALBUM,
            LinkOperation.SET,
            LinkOperation.PLAYLIST,
            LinkOperation.VIDEO_PLAYLIST,
            LinkOperation.STORY,
            LinkOperation.HIGHLIGHT,
        }
    )

    def __init__(
        self,
        links: ILinkInspectionService,
        preparation: IDownloadPreparation,
        routing: DownloadRoutingConfig,
        storage: StorageConfig,
    ) -> None:
        self.links = links
        self.preparation = preparation
        self.routing = routing
        self.storage = storage

    async def inspect_text(self, text: str) -> DownloadFormatInspection:
        """Inspect the single recognized link in a submitted text.

        Args:
            text: Input from the download composer.

        Returns:
            Provider-backed options for one URL, or original-only when no
            single link can be inspected.
        """
        matches = self.links.scan(text)
        result = DownloadFormatInspection()
        if len(matches) == 1 and (target := matches[0].target) is not None:
            result = await self.inspect(target.url)
        return result

    async def inspect(self, url: str) -> DownloadFormatInspection:
        """Read provider facts for a single source before download.

        Args:
            url: Link from a pending download prompt.
        Returns:
            Evidence-backed choices, original-only for collections and unknown
            formats, or an explicit unavailable result on provider failure.
        """
        try:
            async with timeout(self.routing.format_inspection_timeout):
                target = await self.links.resolve_final(url)
                result = await self._inspect_target(target)
        except (DownloadRouteError, LinkError, MediaSourceError, TimeoutError):
            result = DownloadFormatInspection(status="unavailable")
        return result

    async def _inspect_target(
        self, target: LinkTarget
    ) -> DownloadFormatInspection:
        result = DownloadFormatInspection()
        if target.operation not in self._collections:
            profile = (
                OutputFormat.VIDEO_1080
                if target.channel is DownloadChannel.YOUTUBE
                else OutputFormat.ORIGINAL
            )
            async with aclosing(
                self.preparation.prepare(target, output_format=profile)
            ) as items:
                member = await anext(items, None)
                if member is None or member.kind == "unavailable":
                    result = DownloadFormatInspection(status="unavailable")
                elif member.kind == "asset" and (
                    member.asset.size_bytes is None
                    or member.asset.size_bytes <= self.storage.max_file_size
                ):
                    result = self._choices(target, member.asset)
        return result

    @staticmethod
    def _choices(
        target: LinkTarget, asset: MediaAsset
    ) -> DownloadFormatInspection:
        width, height = asset.metadata.width, asset.metadata.height
        resolutions = set(asset.native_resolutions)
        if asset.kind is MediaKind.VIDEO and width and height:
            resolutions.add(min(width, height))
        supported = FormatChoices.for_target(target)
        choices = [OutputFormat.ORIGINAL]
        if asset.kind is MediaKind.VIDEO:
            choices.extend(
                option
                for option in OutputFormat.video()
                if option.height in resolutions and option in supported
            )
        if asset.kind is MediaKind.AUDIO or asset.has_audio is True:
            choices.extend(
                option
                for option in (OutputFormat.AUDIO, *OutputFormat.mp3())
                if option in supported
            )
        return DownloadFormatInspection(
            tuple(choices),
            tuple(sorted(resolutions)),
            "available" if len(choices) > 1 or resolutions else "undisclosed",
        )
