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
from src.apps.channels.instagram.stories.infra.http.polling import StoryPolling
from src.apps.channels.instagram.stories.infra.http.viewer import (
    InstagramStoryViewer,
)


class InstagramStoriesProvider(Provider):
    polling = provide(StoryPolling, scope=Scope.APP)
    viewer = provide(InstagramStoryViewer, scope=Scope.APP)
    catalogue = provide(
        StoriesCatalogue, provides=IStoriesCatalogue, scope=Scope.APP
    )
    queries = provide(
        InstagramStories, provides=IInstagramStories, scope=Scope.APP
    )
