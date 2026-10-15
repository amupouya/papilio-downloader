from papilio.infra.db.schema.entity import BaseEntity
from papilio.infra.db.schema.fields import BigIntField, BoolField, CharField


class PlaylistShareModel(BaseEntity):
    playlist_id: str = CharField(36, primary_key=True)
    owner_id: int = BigIntField()
    token: str = CharField(32)
    allow_add: bool = BoolField(default=False)
    revoked: bool = BoolField(default=False)
