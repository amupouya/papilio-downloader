from dishka import Provider, Scope, provide

from src.apps.channels.youtube.shorts.app.interfaces.downloads import (
    IYouTubeShorts,
)
from src.apps.channels.youtube.shorts.app.pipelines.downloads import (
    ShortDownloads,
)


class YouTubeShortsProvider(Provider):
    scope = Scope.APP

    downloads = provide(ShortDownloads, provides=IYouTubeShorts)
