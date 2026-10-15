from dishka import Provider, Scope, provide

from src.modules.storage.app.archive import ArtifactArchive
from src.modules.storage.app.cleanup import ArtifactCleanup
from src.modules.storage.app.collections import CollectionArtifacts
from src.modules.storage.app.playlists import PlaylistArtifacts
from src.modules.storage.app.restore import ArtifactRestore
from src.modules.storage.infra.collections import LocalCollections
from src.modules.storage.infra.content_objects import ContentAddressedObjects
from src.modules.storage.infra.files import LocalArtifacts
from src.modules.storage.infra.mysql import ArchiveRepository
from src.modules.storage.infra.playlists import LocalPlaylistFiles
from src.modules.storage.interfaces import (
    ArchiveData,
    ArtifactFiles,
    ArtifactObjects,
    CollectionFiles,
    IArtifactArchive,
    IArtifactCleanup,
    IArtifactRestore,
    ICollectionArtifacts,
    IPlaylistArtifacts,
    PlaylistFiles,
)
from src.modules.storage.tasks.schedulers import (
    ArchiveAttemptTask,
    ArchiveOldAttempts,
)


class StorageProvider(Provider):
    scope = Scope.REQUEST
    files = provide(LocalArtifacts, provides=ArtifactFiles, scope=Scope.APP)
    objects = provide(
        ContentAddressedObjects, provides=ArtifactObjects, scope=Scope.APP
    )
    archive_data = provide(ArchiveRepository, provides=ArchiveData)
    archive = provide(ArtifactArchive, provides=IArtifactArchive)
    restore = provide(ArtifactRestore, provides=IArtifactRestore)
    cleanup = provide(ArtifactCleanup, provides=IArtifactCleanup)
    collection_files = provide(
        LocalCollections, provides=CollectionFiles, scope=Scope.APP
    )
    collections = provide(CollectionArtifacts, provides=ICollectionArtifacts)
    playlist_files = provide(
        LocalPlaylistFiles, provides=PlaylistFiles, scope=Scope.APP
    )
    playlists = provide(PlaylistArtifacts, provides=IPlaylistArtifacts)
    archive_task = provide(ArchiveAttemptTask)
    archive_old = provide(ArchiveOldAttempts)
