from dishka import Provider, Scope, provide

from .app.interfaces.reads import IThreadsPostGateway, IThreadsPosts
from .app.services.posts import ThreadsPosts
from .infra.http.client import ThreadsPostGateway


class ThreadsPostsProvider(Provider):
    scope = Scope.APP

    gateway = provide(ThreadsPostGateway, provides=IThreadsPostGateway)
    posts = provide(ThreadsPosts, provides=IThreadsPosts)
