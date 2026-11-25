from papilio.infra.db.schema.entity import PersistenceEntity
from papilio.infra.db.schema.fields import EnumField, TextField
from papilio.infra.db.schema.postgresql import PermutedBigIntField

from src.shared.enums.channels import DownloadChannel


class SourceCredentialModel(PersistenceEntity):
    id: int = PermutedBigIntField(primary_key=True)
    channel: DownloadChannel = EnumField(
        DownloadChannel, length=55, unique=True
    )
    ciphertext: str = TextField()
