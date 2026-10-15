from papilio.infra.db.schema.entity import BaseEntity
from papilio.infra.db.schema.fields import BigIntField, CharField, IntField


class UserPreferenceModel(BaseEntity):
    owner_id: int = BigIntField(primary_key=True)
    mode: str = CharField(8)
    max_height: int | None = IntField(default=None, nullable=True)
