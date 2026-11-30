from src.apps.core.downloader.download.domain.models.files import DownloadItem
from src.apps.core.downloader.handler.domain.enums.status import DownloadStatus
from src.apps.core.downloader.handler.domain.models.work import (
    DownloadJobCompletion,
)
from src.shared.enums.channels import DownloadChannel


class DownloadCompletionPolicy:
    @staticmethod
    def complete(
        items: tuple[DownloadItem, ...],
        *,
        channel: DownloadChannel | None,
        failure: str | None,
    ) -> DownloadJobCompletion:
        """Classify the final job and count committed files and bytes.

        Args:
            items: File outcomes in source order, excluding unobserved files.
            channel: Route resolved from the input link, if known.
            failure: Expected error that ended the download early, if any.
        Returns:
            The job completion with the original item outcomes unchanged.
        """
        stored_files = 0
        stored_bytes = 0
        for item in items:
            if item.kind == "stored":
                stored_files += 1
                stored_bytes += item.size_bytes
        status = DownloadStatus.from_outcome(
            stored=stored_files, total=len(items), failure=failure
        )
        return DownloadJobCompletion(
            status=status,
            items=items,
            channel=channel,
            failure=failure,
            stored_files=stored_files,
            stored_bytes=stored_bytes,
        )
