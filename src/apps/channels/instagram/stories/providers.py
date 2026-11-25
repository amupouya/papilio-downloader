from dishka import Provider, Scope, provide

from src.apps.channels.instagram.stories.app.interfaces.queries import (
    IInstagramStories,
)
from src.apps.channels.instagram.stories.app.queries.media import (
    InstagramStories,
)


class InstagramStoriesProvider(Provider):
    queries = provide(
        InstagramStories, provides=IInstagramStories, scope=Scope.APP
    )
