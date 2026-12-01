"""Search and filter administrator audit history."""

from typing import Annotated

from dishka.integrations.fastapi import DishkaRoute, FromDishka
from fastapi import APIRouter, Depends, Query
from papilio.api.responses.envelope import APIResponse
from papilio.types.aliases import IdType

from src.apps.core.access.audit.app.services.search import AuditSearchService
from src.apps.core.access.audit.domain.dtos.search import AuditSearch
from src.apps.core.access.audit.routers.schemas.entries import AuditOutput
from src.apps.core.access.audit.routers.schemas.search import AuditMeta
from src.apps.core.access.auth.routers.dependencies.authorization import (
    require_admin,
)

router = APIRouter(
    prefix="/admin",
    route_class=DishkaRoute,
    dependencies=[Depends(require_admin("audit"))],
)


@router.get("/audit", response_model=APIResponse[AuditOutput, AuditMeta])
async def get_audit(
    data: Annotated[AuditSearch, Query()],
    query: FromDishka[AuditSearchService],
) -> APIResponse[AuditOutput, AuditMeta]:
    """Search operations and return collection-wide filter options."""
    page = await query.search(data)
    options = await query.get_options()
    return APIResponse[AuditOutput, AuditMeta](
        success=True,
        data=AuditOutput.from_objs(page.items),
        meta=AuditMeta.from_search(data, page, options),
    )


@router.get(
    "/users/{actor_id}/audit",
    response_model=APIResponse[AuditOutput, AuditMeta],
)
async def get_actor_audit(
    actor_id: IdType,
    data: Annotated[AuditSearch, Query()],
    query: FromDishka[AuditSearchService],
) -> APIResponse[AuditOutput, AuditMeta]:
    """Search one actor's history and return options scoped to that actor."""
    page = await query.search(data, actor_id=actor_id)
    options = await query.get_options(actor_id=actor_id)
    return APIResponse[AuditOutput, AuditMeta](
        success=True,
        data=AuditOutput.from_objs(page.items),
        meta=AuditMeta.from_search(data, page, options),
    )
