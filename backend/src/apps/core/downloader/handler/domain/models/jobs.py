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


class DownloadJobModel(PersistenceEntity):
    id: int = PermutedBigIntField(primary_key=True)
    profile_id: int = ForeignKeyField(
        "tbl_user_profiles.id", ondelete="RESTRICT", index=True
    )
    source_url: str = TextField()
    status: DownloadStatus = EnumField(DownloadStatus, length=16)
    items: list[JobItem] | None = JSONBField(
        none_as_null=True, default=None, nullable=True
    )
    failure: str | None = TextField(default=None, nullable=True)

    @classmethod
    def ready(cls, profile_id: int, url: str) -> "DownloadJobModel":
        """Construct a new job awaiting its first claim."""
        return cls(
            profile_id=profile_id, source_url=url, status=DownloadStatus.READY
        )
