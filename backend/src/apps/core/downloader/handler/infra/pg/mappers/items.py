from src.apps.core.downloader.download.domain.results.files import DownloadItem
from src.apps.core.downloader.handler.domain.results.jobs import JobItem
from src.shared.enums.channels import DownloadChannel


class DownloadJobItemsMapper:
    @staticmethod
    def to_records(
        items: tuple[DownloadItem, ...], channel: DownloadChannel | None
    ) -> list[JobItem]:
        """Adapt file outcomes to the job's stored JSON array.

        Args:
            items: Observed file outcomes in source order.
            channel: Job's resolved source, when known.
        Returns:
            Per-file records preserving order and omitted fields.
        """
        records: list[JobItem] = []
        for item in items:
            if item.kind == "stored":
                record = JobItem(position=item.position, file_id=item.file_id)
                if channel is not None:
                    record["channel"] = channel.value
            else:
                record = JobItem(position=item.position, reason=item.reason)
            records.append(record)
        return records
