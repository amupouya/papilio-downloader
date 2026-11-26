from src.apps.core.downloader.download.domain.errors import DownloadRouteError
from src.apps.core.downloader.download.domain.routing import DownloadRouting
from src.apps.core.downloader.links.domain.results.targets import LinkMatch


def check_download_match(match: LinkMatch) -> LinkMatch:
    """Keep one link match readable even when its operation cannot download."""
    if match.target is not None:
        try:
            DownloadRouting.check_admission(match.target.operation)
        except DownloadRouteError as error:
            match = LinkMatch(match.offset, error=str(error))
    return match
