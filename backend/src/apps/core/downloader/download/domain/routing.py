from src.apps.core.downloader.download.domain.errors import DownloadRouteError
from src.apps.core.downloader.links.domain.enums.operations import (
    LinkOperation,
)
from src.apps.core.downloader.links.domain.results.targets import LinkTarget


class DownloadRouting:
    @staticmethod
    def check_operation(operation: LinkOperation) -> None:
        if operation is LinkOperation.REDIRECT:
            raise DownloadRouteError("unresolved_download_link")
        DownloadRouting.check_admission(operation)

    @staticmethod
    def check_admission(operation: LinkOperation) -> None:
        if operation is LinkOperation.SEARCH:
            raise DownloadRouteError("not_a_download")

    @staticmethod
    def identity(target: LinkTarget) -> str:
        if target.identity is None:
            raise DownloadRouteError("missing_download_identity")
        return target.identity

    @staticmethod
    def owner(target: LinkTarget) -> str:
        if target.owner is None:
            raise DownloadRouteError("missing_download_owner")
        return target.owner
