"""Lifetime totals of confirmed deliveries for one bot profile."""

from papilio.infra.db.schema.entity import BaseEntity
from papilio.infra.db.schema.fields import BigIntField, ForeignKeyField


class UserTotalModel(BaseEntity):
    profile_id: int = ForeignKeyField(
        "tbl_user_profiles.id", primary_key=True, ondelete="CASCADE"
    )
    download_count: int = BigIntField()
    download_bytes: int = BigIntField()
