from dishka.integrations.fastapi import DishkaRoute, FromDishka
from fastapi import APIRouter, Depends
from papilio.api.responses.envelope import APIResponse
from papilio.errors.exceptions import ValidationException

from src.apps.core.access.auth.routers.dependencies.authorization import (
    require_admin,
)
from src.apps.core.downloader.links.app.interfaces.links import (
    ILinkInspectionService,
)
from src.apps.core.downloader.links.domain.errors import LinkError
from src.apps.core.downloader.links.routers.schemas.inspections import (
    LinkInspectionInput,
    LinkInspectionOutput,
    LinkMatchOutput,
    LinkTextInput,
)

router = APIRouter(
    prefix="/admin/downloader/links",
    route_class=DishkaRoute,
    dependencies=[Depends(require_admin("downloader"))],
)


@router.post(
    "/inspections", response_model=APIResponse[LinkInspectionOutput, None]
)
async def inspect_link(
    data: LinkInspectionInput, links: FromDishka[ILinkInspectionService]
) -> APIResponse[LinkInspectionOutput, None]:
    """Classify one input locally, without publishing or echoing its URL."""
    try:
        target = links.resolve(data.url)
    except LinkError as error:
        raise ValidationException.get_invalid_input(
            [ValidationException("Invalid link", str(error), ["url"])]
        ) from None
    return APIResponse[LinkInspectionOutput, None].from_data(
        LinkInspectionOutput.from_obj(target)
    )


@router.post("/scans", response_model=APIResponse[LinkMatchOutput, None])
async def scan_links(
    data: LinkTextInput, links: FromDishka[ILinkInspectionService]
) -> APIResponse[LinkMatchOutput, None]:
    """Classify links in text order without following remote redirects."""
    try:
        matches = links.scan(data.text)
    except LinkError as error:
        raise ValidationException.get_invalid_input(
            [ValidationException("Invalid link text", str(error), ["text"])]
        ) from None
    return APIResponse[LinkMatchOutput, None].from_data(
        LinkMatchOutput.from_objs(matches)
    )
