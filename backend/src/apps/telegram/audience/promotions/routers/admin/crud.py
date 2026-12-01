from typing import Annotated

from dishka.integrations.fastapi import DishkaRoute, FromDishka
from fastapi import APIRouter, Depends, Query
from papilio.api.responses.envelope import APIResponse
from papilio.api.responses.meta import PagerMeta
from papilio.types.aliases import IdType

from src.apps.core.access.auth.routers.dependencies.authorization import (
    require_admin,
)
from src.apps.telegram.audience.promotions.app.interfaces.promotions import (
    IPromotionReaderService,
    ITelegramPromotions,
)
from src.apps.telegram.audience.promotions.domain.dtos.crud import (
    PromotionPage,
    PromotionPatch,
    PromotionWrite,
)
from src.apps.telegram.audience.promotions.routers.schemas.outputs import (
    PromotionOutput,
)
from src.shared.http.filters import ListMeta

router = APIRouter(
    prefix="/admin/telegram/bots/{bot_id:int}/promotions",
    route_class=DishkaRoute,
    dependencies=[Depends(require_admin("telegram"))],
)


@router.get("", response_model=APIResponse[PromotionOutput, ListMeta])
async def list_promotions(
    bot_id: IdType,
    query: Annotated[PromotionPage, Query()],
    promotions: FromDishka[IPromotionReaderService],
) -> APIResponse[PromotionOutput, ListMeta]:
    """List promotion settings belonging to this bot."""
    page = await promotions.list(bot_id, query)
    return APIResponse[PromotionOutput, ListMeta](
        success=True,
        data=PromotionOutput.from_objs(page.items),
        meta=ListMeta(
            pager=PagerMeta.from_total(
                query.page, query.per_page, page.total_items
            ),
            filters=[],
        ),
    )


@router.get("/{id:int}", response_model=APIResponse[PromotionOutput, None])
async def get_promotion(
    bot_id: IdType,
    id: IdType,
    promotions: FromDishka[IPromotionReaderService],
) -> APIResponse[PromotionOutput, None]:
    """Read one promotion and its appearance settings."""
    row = await promotions.get(bot_id, id)
    return APIResponse[PromotionOutput, None].from_data(
        PromotionOutput.from_obj(row)
    )


@router.put("", response_model=APIResponse[PromotionOutput, None])
async def put_promotion(
    bot_id: IdType,
    data: PromotionWrite,
    promotions: FromDishka[ITelegramPromotions],
) -> APIResponse[PromotionOutput, None]:
    """Add a public channel or refresh its identity and supplied settings."""
    row = await promotions.save(bot_id, data)
    return APIResponse[PromotionOutput, None].from_data(
        PromotionOutput.from_obj(row)
    )


@router.patch("/{id:int}", response_model=APIResponse[PromotionOutput, None])
async def patch_promotion(
    bot_id: IdType,
    id: IdType,
    data: PromotionPatch,
    promotions: FromDishka[ITelegramPromotions],
) -> APIResponse[PromotionOutput, None]:
    """Activate, pause or update the banner without deleting history."""
    row = await promotions.change(bot_id, id, data)
    return APIResponse[PromotionOutput, None].from_data(
        PromotionOutput.from_obj(row)
    )
