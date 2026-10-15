from dishka import Provider, Scope, provide

from src.modules.storage.app.archive import ArtifactArchive
from src.modules.storage.app.cleanup import ArtifactCleanup
from src.modules.storage.app.collections import CollectionArtifacts
from src.modules.storage.app.playlists import PlaylistArtifacts
from src.modules.storage.infra.collections import LocalCollections
from src.modules.storage.infra.content_objects import ContentAddressedObjects
from src.modules.storage.infra.files import LocalArtifacts
from src.modules.storage.infra.playlists import LocalPlaylistFiles
from src.modules.storage.interfaces import (
    ArtifactFiles,
    ArtifactObjects,
    CollectionFiles,
    IArtifactArchive,
    IArtifactCleanup,
    ICollectionArtifacts,
    IPlaylistArtifacts,
    PlaylistFiles,
)


class StorageProvider(Provider):
    scope = Scope.APP
    files = provide(LocalArtifacts, provides=ArtifactFiles)
    objects = provide(ContentAddressedObjects, provides=ArtifactObjects)
    archive = provide(ArtifactArchive, provides=IArtifactArchive)
    cleanup = provide(ArtifactCleanup, provides=IArtifactCleanup)
    collection_files = provide(LocalCollections, provides=CollectionFiles)
    collections = provide(CollectionArtifacts, provides=ICollectionArtifacts)
    playlist_files = provide(LocalPlaylistFiles, provides=PlaylistFiles)
    playlists = provide(PlaylistArtifacts, provides=IPlaylistArtifacts)
