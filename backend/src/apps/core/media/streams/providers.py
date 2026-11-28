from dishka import Provider, Scope, provide

from src.apps.core.media.streams.app.interfaces.downloads import (
    IDirectMedia,
    IMediaStreams,
)
from src.apps.core.media.streams.app.interfaces.manifests import (
    IManifestTransfer,
)
from src.apps.core.media.streams.app.pipelines.downloads import (
    MediaStreams,
)
from src.apps.core.media.streams.infra.http.streams import ManifestTransfer
from src.apps.core.media.streams.infra.http.transfers import MediaTransfer


class MediaStreamsProvider(Provider):
    scope = Scope.APP

    direct = provide(MediaTransfer, provides=IDirectMedia)
    streams = provide(ManifestTransfer, provides=IManifestTransfer)
    transfer = provide(MediaStreams, provides=IMediaStreams)
