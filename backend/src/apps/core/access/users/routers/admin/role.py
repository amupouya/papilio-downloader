"""Assign roles to operator accounts."""

from typing import Annotated

from dishka.integrations.fastapi import DishkaRoute, FromDishka
from fastapi import APIRouter, Depends
from papilio.api.responses.envelope import APIResponse
from papilio.types.aliases import IdType

from src.apps.core.access.auth.domain.models.identity import AdminIdentity
from src.apps.core.access.auth.routers.dependencies.authorization import (
    require_admin,
)
from src.apps.core.access.auth.routers.dependencies.identity import (
    current_admin,
)
from src.apps.core.access.users.app.interfaces.writes import (
    IUserRoleService,
)
from src.apps.core.access.users.domain.dtos.crud import (
    UserRoleUpdate,
)
from src.apps.core.access.users.routers.schemas.outputs import UserOutput

router = APIRouter(
    prefix="/admin/users",
    route_class=DishkaRoute,
    dependencies=[Depends(require_admin("access"))],
)


@router.patch("/{id}/role", response_model=APIResponse[UserOutput, None])
async def patch_user_role(
    id: IdType,
    data: UserRoleUpdate,
    actor: Annotated[AdminIdentity, Depends(current_admin)],
    command: FromDishka[IUserRoleService],
) -> APIResponse[UserOutput, None]:
    """Replace an account's role through the dedicated role command.

    Args:
        id: Internal user identity validated from the public path by Papilio.
        data: Required target role identity from the request body.
        actor: The authenticated operator making the change.
        command: Request-scoped role command checking role existence.

    Returns:
        The updated account HTTP output without credentials.

    Raises:
        NotFoundException: The user or referenced role does not exist.
    """
    user = await command.update(id, data, actor_id=actor.user_id)
    output = UserOutput.from_obj(user)
    return APIResponse[UserOutput, None].from_data(output)
