from src.apps.core.downloader.download.domain.errors import DownloadRouteError
from src.apps.core.downloader.links.domain.enums.operations import (
    LinkOperation,
)


class DownloadRouting:
    @staticmethod
    def check_operation(operation: LinkOperation) -> None:
        if operation is LinkOperation.REDIRECT:
            raise DownloadRouteError("unresolved_download_link")
        if operation is LinkOperation.SEARCH:
            raise DownloadRouteError("not_a_download")
