from dishka import Provider, Scope, provide

from src.apps.channels.youtube.videos.app.interfaces.downloads import (
    IVideoCatalogue,
    IVideoTransfer,
    IYouTubeVideos,
)
from src.apps.channels.youtube.videos.app.interfaces.shorts import (
    IYouTubeShorts,
)
from src.apps.channels.youtube.videos.app.pipelines.downloads import (
    VideoDownloads,
)
from src.apps.channels.youtube.videos.app.pipelines.shorts import (
    ShortDownloads,
)
from src.apps.channels.youtube.videos.infra.catalogues.videos import (
    YouTubeCatalogue,
)
from src.apps.channels.youtube.videos.infra.http.transfers import VideoTransfer


class YouTubeVideosProvider(Provider):
    scope = Scope.APP

    catalogue = provide(YouTubeCatalogue, provides=IVideoCatalogue)
    transfer = provide(VideoTransfer, provides=IVideoTransfer)
    downloads = provide(VideoDownloads, provides=IYouTubeVideos)
    shorts = provide(ShortDownloads, provides=IYouTubeShorts)
