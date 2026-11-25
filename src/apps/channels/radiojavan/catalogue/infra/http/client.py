from pydantic import SecretStr, ValidationError

from src.apps.channels.radiojavan.catalogue.app.interfaces.catalogues import (
    RadioJavanType,
)
from src.shared.enums.media import MediaKind
from src.shared.infra.http.catalogues import CatalogueHTTP
from src.shared.infra.radiojavan import mappers
from src.shared.infra.radiojavan.requests import (
    catalogue_request,
    public_catalogue_url,
)
from src.shared.infra.radiojavan.schemas import RadioMedia
from src.shared.media.errors import MediaSourceError
from src.shared.media.results import MediaAsset


class RadioJavanCatalogue:
    def __init__(self, http: CatalogueHTTP) -> None:
        self.http = http

    async def media(
        self,
        kind: RadioJavanType,
        identity: str,
        api_key: SecretStr | None = None,
    ) -> MediaAsset:
        if api_key is None:
            url, headers = public_catalogue_url(kind, identity), None
        else:
            url, headers = catalogue_request(kind, identity, api_key)
        try:
            record = RadioMedia.model_validate(
                await self.http.object(url, headers=headers)
            )
        except ValidationError:
            raise MediaSourceError("invalid_radiojavan_media") from None
        media_kind = MediaKind.VIDEO if kind == "video" else MediaKind.AUDIO
        return mappers.media(record, media_kind)
