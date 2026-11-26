from dishka import Provider, Scope, provide

from src.apps.channels.instagram.posts.app.interfaces.catalogues import (
    IPostsCatalogue,
)
from src.apps.channels.instagram.posts.app.interfaces.queries import (
    IInstagramPosts,
)
from src.apps.channels.instagram.posts.app.queries.media import InstagramPosts
from src.apps.channels.instagram.posts.infra.catalogues.media import (
    PostsCatalogue,
)


class InstagramPostsProvider(Provider):
    catalogue = provide(
        PostsCatalogue, provides=IPostsCatalogue, scope=Scope.APP
    )
    queries = provide(
        InstagramPosts, provides=IInstagramPosts, scope=Scope.APP
    )
