from dishka import Provider, Scope, provide

from src.apps.core.media.formats.app.interfaces.preferences import (
    IFormatPreferenceRecords,
    IFormatPreferences,
)
from src.apps.core.media.formats.app.services.preferences import (
    FormatPreferences,
)
from src.apps.core.media.formats.infra.pg.repositories.preferences import (
    FormatPreferenceRepository,
)


class MediaFormatsProvider(Provider):
    scope = Scope.REQUEST
    records = provide(
        FormatPreferenceRepository, provides=IFormatPreferenceRecords
    )
    preferences = provide(FormatPreferences, provides=IFormatPreferences)
