"""User resources with password-verified self-account password changes."""

from typing import Annotated

from dishka.integrations.fastapi import DishkaRoute, FromDishka
from fastapi import APIRouter, Depends, Query
from papilio.api.responses.envelope import APIResponse
from papilio.api.responses.meta import PagerMeta
from papilio.types.aliases import IdType

from src.apps.core.access.auth.routers.dependencies.authorization import (
    require_admin,
)
from src.apps.core.access.users.app.interfaces.services import IUserService
from src.apps.core.access.users.app.interfaces.writes import (
    IUserCreateService,
)
from src.apps.core.access.users.domain.dtos.crud import (
    UserCreate,
    UserList,
    UserUpdate,
)
from src.apps.core.access.users.routers.dependencies.account import (
    user_profile_patch,
)
from src.apps.core.access.users.routers.schemas.outputs import UserOutput
from src.shared.http.filters import (
    ChoiceFilter,
    InputFilter,
    ListMeta,
    LookupFilter,
)

router = APIRouter(
    prefix="/admin/users",
    route_class=DishkaRoute,
    dependencies=[Depends(require_admin("access"))],
)


@router.post("", response_model=APIResponse[UserOutput, None], status_code=201)
async def post_user(
    data: UserCreate,
    command: FromDishka[IUserCreateService],
) -> APIResponse[UserOutput, None]:
    """Create an account through command-owned role checks and hashing.

    Args:
        data: Native validated account input with an optional raw password.
        command: Request-scoped user creation contract.

    Returns:
        The created account HTTP output without raw or hashed credentials.

    Raises:
        NotFoundException: The referenced role does not exist.
        ConflictException: The mobile already belongs to an account.
    """
    user = await command.create(data)
    output = UserOutput.from_obj(user)
    return APIResponse[UserOutput, None].from_data(output)


@router.patch("/{id}", response_model=APIResponse[UserOutput, None])
async def patch_user(
    id: IdType,
    data: Annotated[UserUpdate, Depends(user_profile_patch)],
    service: FromDishka[IUserService],
) -> APIResponse[UserOutput, None]:
    """Update supplied profile fields through the owning service.

    Args:
        id: Internal user identity validated from the public path by Papilio.
        data: Profile patch; contact fields are temporarily rejected.
        service: Request-scoped user service contract.

    Returns:
        The updated account HTTP output without credentials.

    Raises:
        ValidationException: The recognized profile patch is empty.
        NotFoundException: The user does not exist.
        ConflictException: Another user has the supplied mobile.
    """
    user = await service.update(id, data)
    output = UserOutput.from_obj(user)
    return APIResponse[UserOutput, None].from_data(output)


@router.get("", response_model=APIResponse[UserOutput, ListMeta])
async def get_users(
    query: Annotated[UserList, Query()],
    service: FromDishka[IUserService],
) -> APIResponse[UserOutput, ListMeta]:
    """Read a filtered page of accounts without credentials.

    Args:
        query: Native page/per_page and search, role and active filters.
        service: Request-scoped user service contract.

    Returns:
        User HTTP outputs and native paging metadata, including empty pages.
    """
    page = await service.list(query)
    output = UserOutput.from_objs(page.items)
    return APIResponse[UserOutput, ListMeta](
        success=True,
        data=output,
        meta=ListMeta(
            pager=PagerMeta.from_total(
                query.page, query.per_page, page.total_items
            ),
            filters=[
                InputFilter(key="q", title="Search", type="text"),
                LookupFilter(
                    key="role_id",
                    title="Role id",
                    endpoint="/admin/roles",
                    value_key="id",
                    label_key="title",
                ),
                ChoiceFilter.boolean("is_active", "Is active"),
            ],
        ),
    )


@router.get("/{id}", response_model=APIResponse[UserOutput, None])
async def get_user(
    id: IdType,
    service: FromDishka[IUserService],
) -> APIResponse[UserOutput, None]:
    """Read one account without exposing its stored password hash.

    Args:
        id: Internal user identity validated from the public path by Papilio.
        service: Request-scoped user service contract.

    Returns:
        The account HTTP output, preserving nullable email and inactive state.

    Raises:
        NotFoundException: The user does not exist.
    """
    user = await service.get_by_id(id)
    output = UserOutput.from_obj(user)
    return APIResponse[UserOutput, None].from_data(output)


@router.delete("/{id}", response_model=APIResponse[UserOutput, None])
async def delete_user(
    id: IdType,
    service: FromDishka[IUserService],
) -> APIResponse[UserOutput, None]:
    """Delete one account through its owning service.

    Args:
        id: Internal user identity validated from the public path by Papilio.
        service: Request-scoped user service contract.

    Returns:
        The previous account HTTP output without credentials.

    Raises:
        NotFoundException: The user does not exist.
    """
    user = await service.remove(id)
    output = UserOutput.from_obj(user)
    return APIResponse[UserOutput, None].from_data(output)
