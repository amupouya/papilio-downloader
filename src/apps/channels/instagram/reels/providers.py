from dishka import Provider, Scope, provide

from src.apps.channels.instagram.reels.app.interfaces.catalogues import (
    IReelsCatalogue,
)
from src.apps.channels.instagram.reels.app.interfaces.queries import (
    IInstagramReels,
)
from src.apps.channels.instagram.reels.app.queries.media import InstagramReels
from src.apps.channels.instagram.reels.infra.catalogues.media import (
    ReelsCatalogue,
)


class InstagramReelsProvider(Provider):
    catalogue = provide(
        ReelsCatalogue, provides=IReelsCatalogue, scope=Scope.APP
    )
    queries = provide(
        InstagramReels, provides=IInstagramReels, scope=Scope.APP
    )
