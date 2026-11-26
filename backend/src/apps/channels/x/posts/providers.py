from dishka import Provider, Scope, provide

from src.apps.channels.x.posts.app.interfaces.catalogues import IXPostCatalogue
from src.apps.channels.x.posts.app.interfaces.queries import IXPosts
from src.apps.channels.x.posts.app.queries.media import XPosts
from src.apps.channels.x.posts.infra.catalogues.media import XPostCatalogue
from src.apps.channels.x.posts.infra.http.embed import XPostEmbed


class XPostsProvider(Provider):
    scope = Scope.APP
    embed = provide(XPostEmbed)
    catalogue = provide(XPostCatalogue, provides=IXPostCatalogue)
    queries = provide(XPosts, provides=IXPosts)
