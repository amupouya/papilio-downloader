"""Administrative file metadata and transfers through their app contracts."""

from typing import Annotated

from dishka.integrations.fastapi import DishkaRoute, FromDishka
from fastapi import APIRouter, Depends, Query
from papilio.api.responses.envelope import APIResponse
from papilio.api.responses.meta import PagerMeta
from papilio.types.aliases import IdType

from src.apps.core.access.auth.routers.dependencies.authorization import (
    require_admin,
)
from src.apps.core.storage.files.app.helper.urls import FILE_ROUTE
from src.apps.core.storage.files.app.interfaces.services import IFileService
from src.apps.core.storage.files.domain.dtos.reads import (
    FileBatchRead,
    FileList,
)
from src.apps.core.storage.files.routers.schemas.files import (
    FileOutput,
)
from src.shared.http.filters import InputFilter, ListMeta

router = APIRouter(
    prefix=FILE_ROUTE,
    route_class=DishkaRoute,
    dependencies=[Depends(require_admin("storage"))],
)


@router.get("", response_model=APIResponse[FileOutput, ListMeta])
async def get_files(
    query: Annotated[FileList, Query()],
    service: FromDishka[IFileService],
) -> APIResponse[FileOutput, ListMeta]:
    """Read a filtered page of logical metadata without loading file bytes.

    Args:
        query: Native page/per_page, literal case-insensitive name search and
            exact content/MIME filters. App owns page-to-offset conversion.
        service: Existing request-scoped file record service.
    Returns:
        ID-ordered metadata and native paging totals, including empty pages.
        Physical locations and credentials are excluded.
    """
    page = await service.list(query)
    output = FileOutput.from_objs(page.items)
    return APIResponse[FileOutput, ListMeta](
        success=True,
        data=output,
        meta=ListMeta(
            pager=PagerMeta.from_total(
                query.page, query.per_page, page.total_items
            ),
            filters=[
                InputFilter(
                    key="content_id", title="Content id", type="number"
                ),
                InputFilter(
                    key="original_name", title="Original name", type="text"
                ),
                InputFilter(key="mime_type", title="Mime type", type="text"),
            ],
        ),
    )


@router.get("/batch", response_model=APIResponse[FileOutput, None])
async def get_file_batch(
    query: Annotated[FileBatchRead, Query()],
    service: FromDishka[IFileService],
) -> APIResponse[FileOutput, None]:
    """Read a bounded identity set using the existing native set operation.

    Args:
        query: One to 100 logical file IDs, including repeats and misses.
        service: Existing request-scoped file record service.
    Returns:
        Found metadata once each, omitting missing IDs; order is unspecified.
        No physical contents, locations or credentials are loaded.
    """
    files = await service.get_by_ids(query)
    output = FileOutput.from_objs(files)
    return APIResponse[FileOutput, None].from_data(output)


@router.get("/{id}", response_model=APIResponse[FileOutput, None])
async def get_file(
    id: IdType,
    service: FromDishka[IFileService],
) -> APIResponse[FileOutput, None]:
    """Read required logical metadata independently of physical storage.

    Args:
        id: Native positive logical file identity.
        service: Existing request-scoped file record service.
    Returns:
        Stored logical metadata without a physical location or credentials.
    Raises:
        NotFoundException: No logical file has this identity.
    """
    file = await service.get_by_id(id)
    output = FileOutput.from_obj(file)
    return APIResponse[FileOutput, None].from_data(output)
