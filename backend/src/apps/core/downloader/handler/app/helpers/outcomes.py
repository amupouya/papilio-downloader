from src.apps.core.downloader.download.domain.results.files import DownloadItem
from src.apps.core.downloader.handler.domain.results.jobs import JobItem
from src.shared.enums.channels import DownloadChannel


class DownloadOutcome:
    def __init__(self) -> None:
        self.items: list[JobItem] = []
        self.stored_files = 0
        self.stored_bytes = 0

    def add(self, item: DownloadItem, channel: DownloadChannel) -> None:
        """Collect the job's item record and count only committed bytes.

        Args:
            item: One member's storage outcome in source order.
            channel: Channel resolved for the input link.
        """
        if item.kind == "stored":
            self.stored_files += 1
            self.stored_bytes += item.size_bytes
            self.items.append(
                JobItem(
                    position=item.position,
                    file_id=item.file_id,
                    channel=channel.value,
                )
            )
        else:
            self.items.append(
                JobItem(position=item.position, reason=item.reason)
            )
