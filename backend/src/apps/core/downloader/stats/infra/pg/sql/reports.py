from datetime import datetime
from decimal import Decimal

from sqlalchemy import (
    ColumnElement,
    Numeric,
    Select,
    func,
    literal_column,
    select,
    type_coerce,
)
from sqlmodel import col

from src.apps.core.downloader.handler.domain.enums.status import DownloadStatus
from src.apps.core.downloader.stats.domain.dtos.series import (
    DownloadStatsRange,
)
from src.apps.core.downloader.stats.domain.enums.bucket import StatsBucket
from src.shared.enums.channels import DownloadChannel

from ....domain.dtos.sources import DownloadSourceRange
from ..tables import DownloadStatTable


class DownloadStatsSQL:
    _intervals = {
        StatsBucket.HOUR: literal_column("INTERVAL '1 hour'"),
        StatsBucket.DAY: literal_column("INTERVAL '1 day'"),
    }
    _origin = literal_column("TIMESTAMPTZ '1970-01-01 00:00:00+00'")

    @staticmethod
    def _counts() -> tuple[
        ColumnElement[int],
        ColumnElement[int],
        ColumnElement[int],
        ColumnElement[Decimal],
        ColumnElement[Decimal],
    ]:
        status = col(DownloadStatTable.status)
        return (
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

    @classmethod
    def series(
        cls,
        query: DownloadStatsRange,
    ) -> Select[
        tuple[
            datetime, DownloadChannel | None, int, int, int, Decimal, Decimal
        ]
    ]:
        """Group exact counts by aligned UTC time and channel."""
        source = col(DownloadStatTable.channel)
        time = col(DownloadStatTable.observed_at)
        # Keep the expression fixed so PostgreSQL can match its statistics.
        bucket = func.date_bin(
            cls._intervals[query.bucket],
            time,
            cls._origin,
        )
        stmt = (
            select(bucket, source, *cls._counts())
            .where(time >= query.from_at, time < query.to_at)
            .group_by(bucket, source)
            .order_by(bucket, source)
        )
        if query.channel is not None:
            stmt = stmt.where(source == query.channel)
        return stmt

    @classmethod
    def sources(
        cls, query: DownloadSourceRange
    ) -> Select[
        tuple[DownloadChannel | None, int, int, int, Decimal, Decimal]
    ]:
        """Read exact counts and sizes per source."""
        source = col(DownloadStatTable.channel)
        time = col(DownloadStatTable.observed_at)
        stored, partial, failed, files, size = cls._counts()
        stmt = (
            select(source, stored, partial, failed, files, size)
            .where(time >= query.from_at, time < query.to_at)
            .group_by(source)
            .order_by((stored + partial + failed).desc(), source)
        )
        if query.channel is not None:
            stmt = stmt.where(source == query.channel)
        return stmt
