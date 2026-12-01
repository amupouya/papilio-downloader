"""Read and change the active storage provider."""

from dishka.integrations.fastapi import DishkaRoute, FromDishka
from fastapi import APIRouter, Depends
from papilio.api.responses.envelope import APIResponse
from papilio.types.aliases import IdType

from src.apps.core.access.auth.routers.dependencies.authorization import (
    require_admin,
)
from src.apps.core.storage.providers.app.interfaces.services import (
    IStorageProviderService,
)
from src.apps.core.storage.providers.app.interfaces.writes import (
    IStorageProviderActivityService,
)
from src.apps.core.storage.providers.domain.dtos.crud import (
    StorageProviderActivityUpdate,
)
from src.apps.core.storage.providers.routers.schemas.providers import (
    StorageProviderOutput,
)

router = APIRouter(
    prefix="/admin/storage/providers",
    route_class=DishkaRoute,
    dependencies=[Depends(require_admin("storage"))],
)


@router.get("/active", response_model=APIResponse[StorageProviderOutput, None])
async def get_active_provider(
    service: FromDishka[IStorageProviderService],
) -> APIResponse[StorageProviderOutput, None]:
    """Read the optional active connection's metadata.

    Args:
        service: Request-scoped metadata owner.

    Returns:
        Active metadata; data is omitted when no connection is active.
    """
    provider = await service.find_active()
    output = (
        None if provider is None else StorageProviderOutput.from_obj(provider)
    )
    return APIResponse[StorageProviderOutput, None](success=True, data=output)


@router.patch(
    "/{id}/activity", response_model=APIResponse[StorageProviderOutput, None]
)
async def patch_provider_activity(
    id: IdType,
    data: StorageProviderActivityUpdate,
    command: FromDishka[IStorageProviderActivityService],
) -> APIResponse[StorageProviderOutput, None]:
    """Change activity through the atomic single-active switching command.

    Args:
        id: Native positive target connection identity.
        data: True switches to this connection; False disables only it.
        command: Owning request-scoped activation coordinator.

    Returns:
        Updated target metadata; an empty configuration may be activated.
    """
    provider = await command.update(id, data)
    output = StorageProviderOutput.from_obj(provider)
    return APIResponse[StorageProviderOutput, None].from_data(output)
