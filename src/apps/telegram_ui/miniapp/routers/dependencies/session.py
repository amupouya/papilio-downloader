from typing import Annotated

from dishka.integrations.fastapi import FromDishka, inject
from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from papilio.types.aliases import IdType

from src.apps.core.users.profiles.domain.models.records import UserProfileModel
from src.apps.telegram_ui.miniapp.app.interfaces.sessions import (
    IMiniAppSessions,
)


@inject
async def require_mini_app_user(
    bot_id: IdType,
    bearer: Annotated[HTTPAuthorizationCredentials, Depends(HTTPBearer())],
    sessions: FromDishka[IMiniAppSessions],
) -> UserProfileModel:
    """Resolve the signed user for the bot selected by the route."""
    profile = await sessions.verify(bot_id, bearer.credentials)
    return profile


MiniAppUser = Annotated[UserProfileModel, Depends(require_mini_app_user)]
