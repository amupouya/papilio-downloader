from dishka import Provider, Scope, provide

from src.apps.core.media.conversion.app.interfaces.files import (
    IFormatConverter,
)
from src.apps.core.media.conversion.app.interfaces.mux import ITrackMuxer
from src.apps.core.media.conversion.infra.ffmpeg.conversion import (
    FormatConversion,
)
from src.apps.core.media.conversion.infra.ffmpeg.mux import MP4TrackMuxer


class MediaConversionProvider(Provider):
    scope = Scope.APP
    converter = provide(FormatConversion, provides=IFormatConverter)
    muxer = provide(MP4TrackMuxer, provides=ITrackMuxer)
