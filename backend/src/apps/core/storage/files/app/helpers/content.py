from src.apps.core.storage.configs.domain.enums.backends import StorageBackend
from src.apps.core.storage.files.domain.models.contents import FileContentModel
from src.apps.core.storage.files.domain.results.content import PreparedContent
from src.apps.core.storage.files.domain.results.staging import StagedFile
from src.apps.core.storage.providers.domain.results.records import (
    StorageProviderConnection,
)


def s3_content(
    stored: PreparedContent | StagedFile,
    connection: StorageProviderConnection,
    key: str,
) -> FileContentModel:
    """Prepare the stored content record after an S3 upload.

    Args:
        stored: Verified content details.
        connection: Materialized configuration of the selected provider.
        key: Object key confirmed by the upload.
    Returns:
        The stored content record with its original connection location.
    """
    config = connection.config
    return FileContentModel(
        sha256=stored.sha256,
        nonce=stored.nonce,
        fingerprint=stored.fingerprint,
        size_bytes=stored.size_bytes,
        backend=StorageBackend.S3,
        storage_key=key,
        provider_id=connection.provider_id,
        bucket=config.bucket,
        endpoint_url=str(config.endpoint_url) if config.endpoint_url else None,
        region_name=config.region_name,
    )
