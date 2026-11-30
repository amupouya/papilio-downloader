from dishka import Provider, Scope, provide

from src.apps.channels.soundcloud.sets.app.interfaces.catalogues import (
    ISoundCloudSetCatalogue,
)
from src.apps.channels.soundcloud.sets.app.interfaces.reads import (
    ISoundCloudSets,
)
from src.apps.channels.soundcloud.sets.app.services.members import (
    SoundCloudSets,
)
from src.apps.channels.soundcloud.sets.infra.http.catalogue import (
    SoundCloudSetCatalogue,
)


class SoundCloudSetsProvider(Provider):
    catalogue = provide(
        SoundCloudSetCatalogue,
        provides=ISoundCloudSetCatalogue,
        scope=Scope.APP,
    )
    queries = provide(
        SoundCloudSets, provides=ISoundCloudSets, scope=Scope.APP
    )
