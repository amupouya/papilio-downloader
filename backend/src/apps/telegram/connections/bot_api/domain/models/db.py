from papilio.infra.db.schema.entity import PersistenceEntity
from papilio.infra.db.schema.fields import IntField, TextField


class BotAPISettingsModel(PersistenceEntity):
    api_id: int = IntField()
    encrypted_hash: str = TextField()
