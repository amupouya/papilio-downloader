from src.apps.core.downloader.download.domain.errors import DownloadRouteError
from src.apps.core.downloader.download.domain.routing import DownloadRouting
from src.apps.core.downloader.links.domain.formats import FormatChoices
from src.apps.core.downloader.links.domain.models.targets import LinkMatch
from src.apps.core.media.formats.domain.enums.format import OutputFormat


class DownloadLinkValidator:
    @staticmethod
    def check_download_match(
        match: LinkMatch, output_format: OutputFormat | None = None
    ) -> LinkMatch:
        """Keep one link match readable even when its operation cannot
        download.
        """
        if match.target is not None:
            try:
                DownloadRouting.check_admission(match.target.operation)
                if (
                    output_format is not None
                    and output_format
                    not in FormatChoices.for_target(match.target)
                ):
                    raise DownloadRouteError("download_format_unavailable")
            except DownloadRouteError as error:
                match = LinkMatch(match.offset, error=str(error))
        return match
