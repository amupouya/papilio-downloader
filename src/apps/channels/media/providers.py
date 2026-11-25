from dishka import Provider, Scope, provide

from src.apps.channels.media.app.interfaces.downloads import (
    IChannelMedia,
    IDirectMedia,
)
from src.apps.channels.media.app.pipelines.downloads import ChannelMedia
from src.shared.infra.media.transfers import MediaTransfer


class ChannelMediaProvider(Provider):
    scope = Scope.APP

    direct = provide(MediaTransfer, provides=IDirectMedia)
    transfer = provide(ChannelMedia, provides=IChannelMedia)
