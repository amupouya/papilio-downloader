from dishka import Provider, Scope, provide

from src.apps.channels.soundcloud.sets.app.interfaces.queries import (
    ISoundCloudSets,
)
from src.apps.channels.soundcloud.sets.app.queries.members import (
    SoundCloudSets,
)


class SoundCloudSetsProvider(Provider):
    queries = provide(
        SoundCloudSets, provides=ISoundCloudSets, scope=Scope.APP
    )
