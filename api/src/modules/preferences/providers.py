from dishka import Provider, Scope, provide

from src.modules.preferences.app.interfaces import (
    IUserPreferences,
    PreferenceData,
)
from src.modules.preferences.app.preferences import UserPreferences
from src.modules.preferences.infra.mysql import PreferenceRepository


class PreferenceProvider(Provider):
    scope = Scope.REQUEST
    repository = provide(PreferenceRepository, provides=PreferenceData)
    preferences = provide(UserPreferences, provides=IUserPreferences)
