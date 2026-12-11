from papilio.infra.db.dialects.postgresql import JSONBField
from papilio.infra.db.schema.entity import PersistenceEntity
from papilio.infra.db.schema.fields import (
    EnumField,
    ForeignKeyField,
    TextField,
)
from papilio.infra.db.schema.postgresql import PermutedBigIntField
from papilio.infra.db.table import BaseTable
from sqlalchemy import Index

from src.apps.core.media.formats.domain.enums.format import OutputFormat
from src.downloads.data import DownloadStatus
from src.downloads.types import JobItem


class DownloadJobModel(PersistenceEntity):
    id: int = PermutedBigIntField(primary_key=True)
    profile_id: int = ForeignKeyField(
        "tbl_user_profiles.id", ondelete="RESTRICT", index=True
    )
    source_url: str = TextField()
    output_format: OutputFormat = EnumField(
        OutputFormat,
        length=16,
        default=OutputFormat.ORIGINAL,
        server_default=OutputFormat.ORIGINAL.value,
    )
    status: DownloadStatus = EnumField(DownloadStatus, length=16)
    items: list[JobItem] | None = JSONBField(
        none_as_null=True, default=None, nullable=True
    )
    failure: str | None = TextField(default=None, nullable=True)


class DownloadJobTable(DownloadJobModel, BaseTable, table=True):
    __table_args__ = (
        Index("ix_tbl_download_jobs_recovery", "status", "updated_at", "id"),
    )
