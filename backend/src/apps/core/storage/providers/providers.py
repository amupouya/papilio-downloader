"""Bind storage connection operations to one native request lifetime."""

from dishka import Provider, Scope, provide

from src.apps.core.storage.providers.app.interfaces.repositories import (
    IStorageProviderConfigRepository,
    IStorageProviderRepository,
)
from src.apps.core.storage.providers.app.interfaces.services import (
    IStorageProviderConfigService,
    IStorageProviderService,
)
from src.apps.core.storage.providers.app.interfaces.writes import (
    IStorageProviderActivityService,
    IStorageProviderCreateService,
    IUpdateStorageProviderConfigService,
)
from src.apps.core.storage.providers.app.services.activity import (
    StorageProviderActivityService,
)
from src.apps.core.storage.providers.app.services.configs import (
    StorageProviderConfigService,
)
from src.apps.core.storage.providers.app.services.create import (
    StorageProviderCreateService,
)
from src.apps.core.storage.providers.app.services.records import (
    StorageProviderService,
)
from src.apps.core.storage.providers.app.services.update_config import (
    UpdateStorageProviderConfigService,
)
from src.apps.core.storage.providers.infra.pg.repositories.configs import (
    StorageProviderConfigRepository,
)
from src.apps.core.storage.providers.infra.pg.repositories.records import (
    StorageProviderRepository,
)


class StorageProvider(Provider):
    scope = Scope.REQUEST

    metadata = provide(
        StorageProviderRepository,
        provides=IStorageProviderRepository,
        scope=Scope.REQUEST,
    )
    configurations = provide(
        StorageProviderConfigRepository,
        provides=IStorageProviderConfigRepository,
        scope=Scope.REQUEST,
    )
    metadata_service = provide(
        StorageProviderService,
        provides=IStorageProviderService,
        scope=Scope.REQUEST,
    )
    config_service = provide(
        StorageProviderConfigService,
        provides=IStorageProviderConfigService,
        scope=Scope.REQUEST,
    )
    create_command = provide(
        StorageProviderCreateService,
        provides=IStorageProviderCreateService,
        scope=Scope.REQUEST,
    )
    config_command = provide(
        UpdateStorageProviderConfigService,
        provides=IUpdateStorageProviderConfigService,
        scope=Scope.REQUEST,
    )
    activity_command = provide(
        StorageProviderActivityService,
        provides=IStorageProviderActivityService,
        scope=Scope.REQUEST,
    )
