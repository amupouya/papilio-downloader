from papilio.infra.db.dialects.postgresql import JSONBField
from papilio.infra.db.schema.entity import PersistenceEntity
from papilio.infra.db.schema.fields import (
    EnumField,
    ForeignKeyField,
    TextField,
)
from papilio.infra.db.schema.postgresql import PermutedBigIntField

from src.apps.core.downloader.handler.domain.results.jobs import JobItem
from src.apps.core.downloader.handler.domain.status import DownloadStatus
from src.apps.core.media.formats.domain.options import OutputFormat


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

    @classmethod
    def ready(
        cls,
        profile_id: int,
        url: str,
        output_format: OutputFormat = OutputFormat.ORIGINAL,
    ) -> "DownloadJobModel":
        """Construct a new job awaiting its first claim."""
        return cls(
            profile_id=profile_id,
            source_url=url,
            output_format=output_format,
            status=DownloadStatus.READY,
        )
