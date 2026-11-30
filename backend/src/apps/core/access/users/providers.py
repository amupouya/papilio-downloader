"""Bind user persistence and focused commands to the native request scope."""

from dishka import Provider, Scope, provide

from src.apps.core.access.users.app.interfaces.repositories import (
    IUserRepository,
)
from src.apps.core.access.users.app.interfaces.services import (
    IUserProfileService,
    IUserService,
)
from src.apps.core.access.users.app.interfaces.writes import (
    IUpdateUserProfileService,
    IUserCreateService,
    IUserPasswordService,
    IUserRoleService,
)
from src.apps.core.access.users.app.services.create import UserCreateService
from src.apps.core.access.users.app.services.crud import UserService
from src.apps.core.access.users.app.services.owner import OwnerSetupService
from src.apps.core.access.users.app.services.password import (
    UserPasswordService,
)
from src.apps.core.access.users.app.services.profile import UserProfileService
from src.apps.core.access.users.app.services.role import UserRoleService
from src.apps.core.access.users.app.services.update_profile import (
    UpdateUserProfileService,
)
from src.apps.core.access.users.infra.pg.repositories.crud import (
    UserRepository,
)


class UserProvider(Provider):
    scope = Scope.REQUEST

    repository = provide(UserRepository, provides=IUserRepository)
    owner = provide(OwnerSetupService)
    service = provide(UserService, provides=IUserService)
    profile = provide(UserProfileService, provides=IUserProfileService)
    profile_command = provide(
        UpdateUserProfileService, provides=IUpdateUserProfileService
    )
    create_command = provide(UserCreateService, provides=IUserCreateService)
    role_command = provide(UserRoleService, provides=IUserRoleService)
    password_command = provide(
        UserPasswordService, provides=IUserPasswordService
    )
