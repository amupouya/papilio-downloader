"""Database records for this capability."""

from papilio.infra.db.schema.entity import PersistenceEntity
from papilio.infra.db.schema.fields import (
    BigIntField,
    CharField,
    EnumField,
    ForeignKeyField,
    TextField,
)

from src.apps.core.storage.configs.domain.enums.backends import StorageBackend


class FileContentModel(PersistenceEntity):
    """One masked content record, shared across logical references.

    sha256 covers the stored bytes. fingerprint identifies identical inputs
    for reuse. size_bytes is the original content length.
    storage_key is the absolute local filename or the exact S3 object key.
    The S3 bucket, endpoint and region record the original destination without
    credentials; provider_id identifies the connection used for access.
    """

    sha256: str = CharField(64, index=True)
    nonce: str = CharField(64)
    fingerprint: str = CharField(64, unique=True)
    size_bytes: int = BigIntField()
    backend: StorageBackend = EnumField(StorageBackend, length=5)
    storage_key: str = TextField()
    provider_id: int | None = ForeignKeyField(
        "tbl_storage_providers.id",
        ondelete="RESTRICT",
        nullable=True,
        default=None,
        index=True,
    )
    bucket: str | None = TextField(nullable=True, default=None)
    endpoint_url: str | None = TextField(nullable=True, default=None)
    region_name: str | None = TextField(nullable=True, default=None)


class FileModel(PersistenceEntity):
    content_id: int = ForeignKeyField(
        "tbl_file_contents.id", ondelete="RESTRICT", index=True
    )
    original_name: str = TextField()
    mime_type: str = CharField(255)
