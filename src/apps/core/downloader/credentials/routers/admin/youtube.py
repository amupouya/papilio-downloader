from dishka.integrations.fastapi import DishkaRoute, FromDishka
from fastapi import APIRouter, Depends, HTTPException
from papilio.api.responses.envelope import APIResponse
from papilio.errors.exceptions import ValidationException

from src.apps.core.access.auth.routers.dependencies.authorization import (
    require_admin,
)
from src.apps.core.downloader.credentials.app.interfaces.cookies import (
    IYouTubeCredentials,
)
from src.apps.core.downloader.credentials.domain.errors import CredentialError
from src.apps.core.downloader.credentials.routers.schemas.youtube import (
    YouTubeCookieInput,
    YouTubeCredentialReference,
    YouTubeCredentialStatus,
)

router = APIRouter(
    prefix="/admin/downloader/credentials/youtube",
    route_class=DishkaRoute,
    dependencies=[Depends(require_admin("downloader-credentials"))],
)


@router.get("", response_model=APIResponse[YouTubeCredentialStatus, None])
async def get_youtube_registration(
    credentials: FromDishka[IYouTubeCredentials],
) -> APIResponse[YouTubeCredentialStatus, None]:
    """Check registration without reading or returning a cookie."""
    registered = await credentials.registered()
    return APIResponse[YouTubeCredentialStatus, None].from_data(
        YouTubeCredentialStatus(registered=registered)
    )


@router.put("", response_model=APIResponse[YouTubeCredentialReference, None])
async def put_youtube_registration(
    data: YouTubeCookieInput, credentials: FromDishka[IYouTubeCredentials]
) -> APIResponse[YouTubeCredentialReference, None]:
    """Set the encrypted YouTube session and return only its identity."""
    try:
        id = await credentials.register(data.source)
    except CredentialError as error:
        if str(error) == "credential_encryption_key_required":
            raise HTTPException(
                503, "Cookie storage is not configured"
            ) from None
        raise ValidationException.get_invalid_input(
            [
                ValidationException(
                    "Invalid YouTube cookie file", str(error), ["source"]
                )
            ]
        ) from None
    return APIResponse[YouTubeCredentialReference, None].from_data(
        YouTubeCredentialReference(id=id)
    )
