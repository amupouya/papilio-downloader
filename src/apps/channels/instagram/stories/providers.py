from dishka import Provider, Scope, provide

from src.apps.channels.instagram.stories.app.interfaces.catalogues import (
    IStoriesCatalogue,
)
from src.apps.channels.instagram.stories.app.interfaces.queries import (
    IInstagramStories,
)
from src.apps.channels.instagram.stories.app.queries.media import (
    InstagramStories,
)
from src.apps.channels.instagram.stories.infra.catalogues.media import (
    StoriesCatalogue,
)


class InstagramStoriesProvider(Provider):
    catalogue = provide(
        StoriesCatalogue, provides=IStoriesCatalogue, scope=Scope.APP
    )
    queries = provide(
        InstagramStories, provides=IInstagramStories, scope=Scope.APP
    )
