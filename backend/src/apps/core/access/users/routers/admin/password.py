"""Change operator account passwords."""

from typing import Annotated

from dishka.integrations.fastapi import DishkaRoute, FromDishka
from fastapi import APIRouter, Depends
from papilio.api.responses.envelope import APIResponse

from src.apps.core.access.auth.domain.models.identity import AdminIdentity
from src.apps.core.access.auth.routers.dependencies.authorization import (
    require_admin,
)
from src.apps.core.access.users.app.interfaces.writes import (
    IUserPasswordService,
)
from src.apps.core.access.users.domain.dtos.password import UserPasswordUpdate
from src.apps.core.access.users.routers.dependencies.account import (
    current_account,
)
from src.apps.core.access.users.routers.schemas.outputs import UserOutput

router = APIRouter(
    prefix="/admin/users",
    route_class=DishkaRoute,
    dependencies=[Depends(require_admin("access"))],
)


@router.patch("/{id}/password", response_model=APIResponse[UserOutput, None])
async def patch_user_password(
    data: UserPasswordUpdate,
    identity: Annotated[AdminIdentity, Depends(current_account)],
    command: FromDishka[IUserPasswordService],
) -> APIResponse[UserOutput, None]:
    """Change the current account password after current-password verification.

    Args:
        identity: Matching path and signed-in account identity.
        data: Required raw password validated by Papilio's PasswordType.
        command: Request-scoped password command owning native hashing.

    Returns:
        The updated account HTTP output without raw or hashed credentials.

    Raises:
        UnAuthorizedException: Account or role is unavailable.
        ForbiddenException: Sudo is missing or the target is another account.
    """
    user = await command.update_me(identity, data)
    output = UserOutput.from_obj(user)
    return APIResponse[UserOutput, None].from_data(output)
