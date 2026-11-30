from dishka import Provider, Scope, provide

from src.apps.channels.soundcloud.search.app.interfaces.gateway import (
    ISoundCloudSearchGateway,
)
from src.apps.channels.soundcloud.search.app.interfaces.reads import (
    ISoundCloudSearch,
)
from src.apps.channels.soundcloud.search.app.services.search import (
    SoundCloudSearchService,
)
from src.apps.channels.soundcloud.search.infra.http.client import (
    SoundCloudSearchGateway,
)


class SoundCloudSearchProvider(Provider):
    scope = Scope.APP
    gateway = provide(
        SoundCloudSearchGateway, provides=ISoundCloudSearchGateway
    )
    search = provide(SoundCloudSearchService, provides=ISoundCloudSearch)
