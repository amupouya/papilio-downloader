from dishka import Provider, Scope, alias, provide

from src.config.settings import Runtime
from src.modules.billing.interfaces import Quotas
from src.modules.delivery.interfaces import (
    IDeliveryCommands,
    IOrderedDelivery,
    IReceiptOrigins,
    ItemData,
)
from src.modules.downloads.app.cached import CachedDownloads
from src.modules.downloads.app.commands import Commands
from src.modules.downloads.app.jobs import JobService
from src.modules.downloads.app.playlist_transfer import PlaylistTransfer
from src.modules.downloads.app.queries import DownloadQueries
from src.modules.downloads.app.spotify_collections import SpotifyCollections
from src.modules.downloads.app.worker import Worker
from src.modules.downloads.infra.mysql import JobRepository
from src.modules.downloads.infra.task_publication import NativeTaskPublication
from src.modules.downloads.interfaces import (
    IDownloadCommands,
    IDownloadQueries,
    IDownloadWorker,
    JobData,
    Jobs,
)
from src.modules.downloads.tasks.schedulers import (
    CleanArtifacts,
    Download,
    Recover,
    SpotifyCollectionTask,
)
from src.modules.messaging.inbox.public import IInbox
from src.modules.messaging.outbox.public import IOutbox, MessageTransport
from src.modules.sources.interfaces import ISourceMetadata, ISourceTransfers
from src.modules.storage.interfaces import (
    IArtifactArchive,
    IArtifactCleanup,
    IArtifactRestore,
    ICollectionArtifacts,
    IPlaylistArtifacts,
)


class DownloadProvider(Provider):
    scope = Scope.REQUEST
    repository = provide(JobRepository)
    spotify_collections = provide(SpotifyCollections)
    spotify_task = provide(SpotifyCollectionTask)
    publication = provide(NativeTaskPublication, provides=MessageTransport)
    data_contract = alias(JobRepository, provides=JobData)

    @provide(provides=Jobs)
    def jobs(self, data: JobData, config: Runtime) -> JobService:
        return JobService(data, config)

    worker_contract = alias(Worker, provides=IDownloadWorker)
    commands_contract = alias(Commands, provides=IDownloadCommands)

    @provide
    def cached(
        self,
        jobs: JobData,
        items: ItemData,
        restore: IArtifactRestore,
        config: Runtime,
        metadata: ISourceMetadata,
    ) -> CachedDownloads:
        return CachedDownloads(jobs, items, restore, config, metadata)

    @provide
    def playlist_transfer(
        self,
        sources: ISourceTransfers,
        artifacts: IPlaylistArtifacts,
        config: Runtime,
        cache: CachedDownloads,
    ) -> PlaylistTransfer:
        return PlaylistTransfer(sources, artifacts, config, cache)

    @provide
    def queries(
        self,
        jobs: Jobs,
        quotas: Quotas,
        data: JobData,
        sources: ISourceTransfers,
        origins: IReceiptOrigins,
    ) -> DownloadQueries:
        return DownloadQueries(jobs, quotas, data, sources, origins)

    queries_contract = alias(DownloadQueries, provides=IDownloadQueries)

    download = provide(Download)
    recover = provide(Recover)
    clean_artifacts = provide(CleanArtifacts)

    @provide
    def commands(
        self,
        jobs: Jobs,
        quotas: Quotas,
        settings: Runtime,
        sources: ISourceTransfers,
        outbox: IOutbox,
    ) -> Commands:
        return Commands(jobs, quotas, settings.max_bytes, sources, outbox)

    @provide
    def worker(
        self,
        jobs: Jobs,
        quotas: Quotas,
        sources: ISourceTransfers,
        delivery: IDeliveryCommands,
        artifacts: IArtifactCleanup,
        collections: ICollectionArtifacts,
        ordered: IOrderedDelivery,
        playlist_transfer: PlaylistTransfer,
        data: JobData,
        inbox: IInbox,
        config: Runtime,
        outbox: IOutbox,
        archive: IArtifactArchive,
        cache: CachedDownloads,
    ) -> Worker:
        return Worker(
            jobs,
            quotas,
            sources,
            delivery,
            artifacts,
            collections,
            ordered,
            playlist_transfer,
            data,
            inbox,
            config.delivery_seconds,
            outbox,
            archive,
            cache,
        )
