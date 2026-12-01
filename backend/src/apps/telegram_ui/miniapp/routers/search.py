from typing import Annotated

from dishka.integrations.fastapi import DishkaRoute, FromDishka
from fastapi import APIRouter, Depends, HTTPException, Query
from papilio.api.responses.envelope import APIResponse

from src.apps.telegram_ui.interaction.app.interfaces.views import (
    ITelegramSearch,
)
from src.apps.telegram_ui.interaction.domain.enums.search import SearchFailure
from src.apps.telegram_ui.miniapp.domain.dtos.requests import (
    MiniAppSearchRequest,
)
from src.apps.telegram_ui.miniapp.routers.dependencies.session import (
    require_mini_app_user,
)
from src.apps.telegram_ui.miniapp.routers.schemas.session import (
    MiniAppSearchOutput,
)

router = APIRouter(
    prefix="/telegram/bots/{bot_id:int}/mini-app",
    route_class=DishkaRoute,
    dependencies=[Depends(require_mini_app_user)],
)


@router.get("/search", response_model=APIResponse[MiniAppSearchOutput, None])
async def get_search(
    query: Annotated[MiniAppSearchRequest, Query()],
    catalogue: FromDishka[ITelegramSearch],
) -> APIResponse[MiniAppSearchOutput, None]:
    """Search the same configured sources as the Telegram chat."""
    hits = await catalogue.find(query.source, query.query)
    if isinstance(hits, SearchFailure):
        raise HTTPException(502, "This search provider is unavailable")
    return APIResponse[MiniAppSearchOutput, None].from_data(
        MiniAppSearchOutput.from_objs(hits)
    )
