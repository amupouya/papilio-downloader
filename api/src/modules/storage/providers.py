from dishka import Provider, Scope, provide

from src.modules.storage.app.cleanup import ArtifactCleanup
from src.modules.storage.infra.files import LocalArtifacts
from src.modules.storage.interfaces import ArtifactFiles, IArtifactCleanup


class StorageProvider(Provider):
    scope = Scope.APP
    files = provide(LocalArtifacts, provides=ArtifactFiles)
    cleanup = provide(ArtifactCleanup, provides=IArtifactCleanup)
