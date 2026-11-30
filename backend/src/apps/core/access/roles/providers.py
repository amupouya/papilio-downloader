"""Bind role reads, writes and commands to the native request lifetime."""

from dishka import Provider, Scope, provide

from src.apps.core.access.roles.app.interfaces.reader import IRoleReaderService
from src.apps.core.access.roles.app.interfaces.repositories import (
    IRoleReader,
    IRoleRepository,
    IRoleScopeRepository,
)
from src.apps.core.access.roles.app.interfaces.services import (
    IRoleScopeService,
    IRoleService,
)
from src.apps.core.access.roles.app.interfaces.writes import (
    IEditRoleScopesService,
    IRoleRemoveService,
)
from src.apps.core.access.roles.app.services.crud import RoleService
from src.apps.core.access.roles.app.services.grants import (
    EditRoleScopesService,
)
from src.apps.core.access.roles.app.services.reader import RoleReaderService
from src.apps.core.access.roles.app.services.remove import RoleRemoveService
from src.apps.core.access.roles.app.services.role_scopes import (
    RoleScopeService,
)
from src.apps.core.access.roles.infra.pg.repositories.crud import (
    RoleRepository,
)
from src.apps.core.access.roles.infra.pg.repositories.reader import RoleReader
from src.apps.core.access.roles.infra.pg.repositories.role_scopes import (
    RoleScopeRepository,
)


class RoleProvider(Provider):
    scope = Scope.REQUEST

    roles = provide(RoleRepository, provides=IRoleRepository)
    assignments = provide(RoleScopeRepository, provides=IRoleScopeRepository)
    reader = provide(RoleReader, provides=IRoleReader)
    role_service = provide(RoleService, provides=IRoleService)
    assignment_service = provide(RoleScopeService, provides=IRoleScopeService)
    query = provide(RoleReaderService, provides=IRoleReaderService)
    command = provide(EditRoleScopesService, provides=IEditRoleScopesService)
    remove_command = provide(RoleRemoveService, provides=IRoleRemoveService)
