from dishka import Provider, Scope, provide

from src.apps.channels.instagram.reels.app.interfaces.queries import (
    IInstagramReels,
)
from src.apps.channels.instagram.reels.app.queries.media import InstagramReels


class InstagramReelsProvider(Provider):
    queries = provide(
        InstagramReels, provides=IInstagramReels, scope=Scope.APP
    )
