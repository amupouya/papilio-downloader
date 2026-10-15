from datetime import datetime

from papilio.infra.db.schema.entity import BaseEntity
from papilio.infra.db.schema.fields import CharField, JSONField, TimestampField


class ArchiveManifestModel(BaseEntity):
    token: str = CharField(36, primary_key=True)
    job_id: str = CharField(36, index=True)
    objects: list[dict] = JSONField()
    created_at: datetime = TimestampField()
