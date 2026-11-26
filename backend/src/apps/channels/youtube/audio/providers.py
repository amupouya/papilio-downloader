from dishka import Provider, Scope, provide

from src.apps.channels.youtube.audio.app.interfaces.catalogues import (
    IAudioCatalogue,
)
from src.apps.channels.youtube.audio.app.interfaces.queries import (
    IYouTubeAudio,
)
from src.apps.channels.youtube.audio.app.queries.recordings import YouTubeAudio
from src.apps.channels.youtube.audio.infra.catalogues.audio import (
    YouTubeAudioCatalogue,
)


class YouTubeAudioProvider(Provider):
    scope = Scope.APP

    catalogue = provide(YouTubeAudioCatalogue, provides=IAudioCatalogue)
    queries = provide(YouTubeAudio, provides=IYouTubeAudio)
