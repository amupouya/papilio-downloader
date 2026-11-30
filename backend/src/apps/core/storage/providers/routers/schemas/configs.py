"""Public S3 settings and credential-presence flags."""

from typing import Literal

from papilio.schemas.outputs import BaseOutput

from src.apps.core.storage.providers.domain.models.records import (
    StorageProviderConfigModel,
)


class S3ConfigOutput(BaseOutput):
    bucket: str | None
    endpoint_url: str | None
    region_name: str | None
    addressing_style: Literal["auto", "path", "virtual"] | None
    has_aws_access_key_id: bool
    has_aws_secret_access_key: bool
    has_aws_session_token: bool


class StorageProviderConfigOutput(BaseOutput):
    provider_id: int
    is_empty: bool
    config: S3ConfigOutput


def config_output(
    record: StorageProviderConfigModel,
) -> StorageProviderConfigOutput:
    """Map stored settings to the explicit public connection schema.

    Args:
        record: Materialized internal configuration, including {}.

    Returns:
        Public fields and nonempty-credential flags. Empty settings retain
        null fields and false flags without fabricating SDK defaults.
    """
    config = record.config
    public = S3ConfigOutput.from_dict(
        {
            "bucket": config.get("bucket"),
            "endpoint_url": config.get("endpoint_url"),
            "region_name": config.get("region_name"),
            "addressing_style": config.get("addressing_style"),
            "has_aws_access_key_id": bool(config.get("aws_access_key_id")),
            "has_aws_secret_access_key": bool(
                config.get("aws_secret_access_key")
            ),
            "has_aws_session_token": bool(config.get("aws_session_token")),
        }
    )
    output = StorageProviderConfigOutput(
        provider_id=record.provider_id, is_empty=not config, config=public
    )
    return output
