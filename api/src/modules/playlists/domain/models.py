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


class PlaylistGuardModel(BaseEntity):
    id: int = IntField(primary_key=True)


class PlaylistModel(BaseEntity):
    id: str = CharField(36, primary_key=True)
    owner_id: int = BigIntField()
    request_key: str = CharField(100)
    title: str = CharField(80)
    creation_title: str = CharField(80)
    revision: int = IntField(default=1)
    urls: list[str] = JSONField(default_factory=list)
    deleted: bool = BoolField(default=False)
    created_at: datetime = TimestampField()
