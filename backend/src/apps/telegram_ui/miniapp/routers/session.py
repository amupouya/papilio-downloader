from dishka.integrations.fastapi import DishkaRoute, FromDishka
from fastapi import APIRouter, Response
from papilio.api.responses.envelope import APIResponse
from papilio.types.aliases import IdType

from src.apps.telegram_ui.miniapp.app.interfaces.sessions import (
    IMiniAppSessions,
)
from src.apps.telegram_ui.miniapp.domain.dtos.requests import (
    MiniAppSessionRequest,
)
from src.apps.telegram_ui.miniapp.routers.schemas.session import (
    MiniAppSessionOutput,
)

router = APIRouter(
    prefix="/telegram/bots/{bot_id:int}/mini-app",
    route_class=DishkaRoute,
)


@router.post(
    "/session", response_model=APIResponse[MiniAppSessionOutput, None]
)
async def post_session(
    bot_id: IdType,
    data: MiniAppSessionRequest,
    response: Response,
    sessions: FromDishka[IMiniAppSessions],
) -> APIResponse[MiniAppSessionOutput, None]:
    """Issue an access token from validated Telegram launch data."""
    issued = await sessions.issue(bot_id, data.init_data)
    response.headers["Cache-Control"] = "no-store"
    return APIResponse[MiniAppSessionOutput, None].from_data(
        MiniAppSessionOutput.from_obj(issued)
    )
