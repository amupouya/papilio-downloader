from datetime import datetime
from decimal import Decimal

from sqlalchemy import (
    Numeric,
    Select,
    func,
    literal_column,
    select,
    type_coerce,
)
from sqlmodel import col

from src.apps.core.downloader.handler.domain.status import DownloadStatus
from src.shared.enums.channels import DownloadChannel

from ....domain.dtos.series import DownloadStatsRange, StatsBucket
from ..tables import DownloadStatTable


class DownloadStatsSQL:
    _intervals = {
        StatsBucket.HOUR: literal_column("INTERVAL '1 hour'"),
        StatsBucket.DAY: literal_column("INTERVAL '1 day'"),
    }
    _origin = literal_column("TIMESTAMPTZ '1970-01-01 00:00:00+00'")

    @staticmethod
    def series(
        query: DownloadStatsRange,
    ) -> Select[
        tuple[
            datetime, DownloadChannel | None, int, int, int, Decimal, Decimal
        ]
    ]:
        """Group exact counts by aligned UTC time and channel."""
        source = col(DownloadStatTable.channel)
        time = col(DownloadStatTable.observed_at)
        status = col(DownloadStatTable.status)
        # Keep the expression fixed so PostgreSQL can match its statistics.
        bucket = func.date_bin(
            DownloadStatsSQL._intervals[query.bucket],
            time,
            DownloadStatsSQL._origin,
        )
        stmt = (
            select(
                bucket,
                source,
                func.count().filter(status == DownloadStatus.STORED),
                func.count().filter(status == DownloadStatus.PARTIAL),
                func.count().filter(status == DownloadStatus.FAILED),
                type_coerce(
                    func.sum(col(DownloadStatTable.stored_files)), Numeric()
                ),
                type_coerce(
                    func.sum(col(DownloadStatTable.stored_bytes)), Numeric()
                ),
            )
            .where(time >= query.from_at, time < query.to_at)
            .group_by(bucket, source)
            .order_by(bucket, source)
        )
        if query.channel is not None:
            stmt = stmt.where(source == query.channel)
        return stmt
