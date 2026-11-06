from dishka import Provider, Scope, alias, provide

from src.modules.recognition.interfaces import IRecognitionMaintenance
from src.modules.storage.app.archive import ArtifactArchive
from src.modules.storage.app.cleanup import ArtifactCleanup
from src.modules.storage.app.collections import CollectionArtifacts
from src.modules.storage.app.playlists import PlaylistArtifacts
from src.modules.storage.app.restore import ArtifactRestore
from src.modules.storage.infra.collections import LocalCollections
from src.modules.storage.infra.content_objects import ContentAddressedObjects
from src.modules.storage.infra.files import LocalArtifacts
from src.modules.storage.infra.inspection import ArtifactInspection
from src.modules.storage.infra.mysql import ArchiveRepository
from src.modules.storage.infra.playlists import LocalPlaylistFiles
from src.modules.storage.infra.recognition_inputs import RecognitionInputs
from src.modules.storage.interfaces import (
    ArchiveData,
    ArtifactFiles,
    ArtifactObjects,
    CollectionFiles,
    IArtifactActivity,
    IArtifactArchive,
    IArtifactCleanup,
    IArtifactInspection,
    IArtifactRestore,
    IArtifactRetention,
    ICollectionArtifacts,
    IPlaylistArtifacts,
    IRecognitionInputs,
    PlaylistFiles,
)
from src.modules.storage.tasks.schedulers import (
    ArchiveAttemptTask,
    ArchiveOldAttempts,
    SweepRecognitionInputs,
)


class StorageProvider(Provider):
    scope = Scope.REQUEST
    recognition_inputs = provide(
        RecognitionInputs, provides=IRecognitionInputs, scope=Scope.APP
    )
    inspection = provide(
        ArtifactInspection, provides=IArtifactInspection, scope=Scope.APP
    )
    local_files = provide(LocalArtifacts, scope=Scope.APP)
    files = alias(LocalArtifacts, provides=ArtifactFiles)
    activity = alias(LocalArtifacts, provides=IArtifactActivity)
    objects = provide(
        ContentAddressedObjects, provides=ArtifactObjects, scope=Scope.APP
    )
    archive_data = provide(ArchiveRepository, provides=ArchiveData)
    archive = provide(ArtifactArchive, provides=IArtifactArchive)
    restore = provide(ArtifactRestore, provides=IArtifactRestore)

    @provide(provides=IArtifactCleanup)
    def cleanup(
        self,
        files: ArtifactFiles,
        recognition: IRecognitionMaintenance,
        retention: IArtifactRetention,
    ) -> ArtifactCleanup:
        return ArtifactCleanup(files, recognition, retention)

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
    sweep_recognition = provide(SweepRecognitionInputs)
