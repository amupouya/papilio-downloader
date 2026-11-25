from dishka import Provider, Scope, provide

from src.apps.channels.soundcloud.sets.app.interfaces.catalogues import (
    ISoundCloudSetCatalogue,
)
from src.apps.channels.soundcloud.sets.app.interfaces.queries import (
    ISoundCloudSets,
)
from src.apps.channels.soundcloud.sets.app.queries.members import (
    SoundCloudSets,
)
from src.apps.channels.soundcloud.sets.infra.catalogues.media import (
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
