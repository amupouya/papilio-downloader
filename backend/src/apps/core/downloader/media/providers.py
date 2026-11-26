from dishka import Provider, Scope, provide

from src.apps.core.downloader.media.app.interfaces.downloads import (
    IDirectMedia,
    IDownloaderMedia,
)
from src.apps.core.downloader.media.app.interfaces.manifests import (
    IManifestTransfer,
    ITrackMuxer,
)
from src.apps.core.downloader.media.app.pipelines.downloads import (
    DownloaderMedia,
)
from src.apps.core.downloader.media.infra.http.streams import ManifestTransfer
from src.apps.core.downloader.media.infra.http.transfers import MediaTransfer
from src.apps.core.downloader.media.infra.mux.mp4 import MP4TrackMuxer


class DownloaderMediaProvider(Provider):
    scope = Scope.APP

    direct = provide(MediaTransfer, provides=IDirectMedia)
    streams = provide(ManifestTransfer, provides=IManifestTransfer)
    muxer = provide(MP4TrackMuxer, provides=ITrackMuxer)
    transfer = provide(DownloaderMedia, provides=IDownloaderMedia)
