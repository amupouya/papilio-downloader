from datetime import datetime

from papilio.infra.db.schema.entity import BaseEntity
from papilio.infra.db.schema.fields import (
    BigIntField,
    BoolField,
    CharField,
    IntField,
    JSONField,
    TimestampField,
)


class AdmissionGuardModel(BaseEntity):
    id: int = IntField(primary_key=True)


class DownloadJobModel(BaseEntity):
    waiting_for: str | None = CharField(36, default=None, nullable=True)
    collection_kind: str | None = CharField(8, default=None, nullable=True)
    pipeline: bool = BoolField(default=False, server_default="0")
    telegram_ready: bool = BoolField(default=False, server_default="0")
    prepare_event_id: str | None = CharField(36, default=None, nullable=True)
    profile: str = CharField(8, default="auto", server_default="auto")
    id: str = CharField(36, primary_key=True)
    owner_id: int = BigIntField()
    parent_id: str | None = CharField(36, default=None, nullable=True)
    parent_position: int | None = IntField(default=None, nullable=True)
    request_key: str = CharField(100)
    url: str = CharField(2048)
    status: str = CharField(24, default="queued")
    bytes: int = BigIntField(default=0)
    media: dict | None = JSONField(
        default=None, nullable=True, none_as_null=True
    )
    filename: str = CharField(120, default="download.dat")
    source_url: str | None = CharField(2048, default=None, nullable=True)
    playlist: dict | None = JSONField(
        default=None, nullable=True, none_as_null=True
    )
    status_message_id: int | None = BigIntField(default=None, nullable=True)
    progress_percent: int | None = IntField(default=None, nullable=True)
    progress_basis: str | None = CharField(8, default=None, nullable=True)
    completed_items: int = IntField(default=0, server_default="0")
    sent_items: int = IntField(default=0, server_default="0")
    total_items: int | None = IntField(default=None, nullable=True)
    error: str | None = CharField(64, default=None, nullable=True)
    token: str | None = CharField(36, default=None, nullable=True)
    receipt: int | None = BigIntField(default=None, nullable=True)
    cancel_requested: bool = BoolField(default=False)
    lease_until: datetime | None = TimestampField(default=None, nullable=True)
    created_at: datetime = TimestampField()
