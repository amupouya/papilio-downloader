from dishka import Provider, Scope, provide

from src.apps.channels.instagram.posts.app.interfaces.queries import (
    IInstagramPosts,
)
from src.apps.channels.instagram.posts.app.queries.media import InstagramPosts


class InstagramPostsProvider(Provider):
    queries = provide(
        InstagramPosts, provides=IInstagramPosts, scope=Scope.APP
    )
