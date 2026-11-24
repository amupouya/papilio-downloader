"""One immutable reporting fact per confirmed download delivery."""

from datetime import datetime

from papilio.infra.db.schema.entity import IdentifiedEntity
from papilio.infra.db.schema.fields import (
    BigIntField,
    EnumField,
    ForeignKeyField,
    IDField,
    TimestampField,
)

from src.shared.enums.channels import DownloadChannel


class UserStatModel(IdentifiedEntity):
    id: int = IDField(autoincrement=False)
    profile_id: int = ForeignKeyField(
        "tbl_user_profiles.id", index=True, ondelete="RESTRICT"
    )
    channel: DownloadChannel = EnumField(DownloadChannel, length=55)
    size_bytes: int = BigIntField()
    count: int = BigIntField(default=1, server_default="1")
    confirmed_at: datetime = TimestampField()
