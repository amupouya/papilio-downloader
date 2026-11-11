from collections.abc import AsyncIterator

import httpx
from dishka import Provider, Scope, alias, provide

from src.config.settings import Runtime
from src.modules.billing.interfaces import Quotas
from src.modules.delivery.interfaces import (
    IDeliveryCommands,
    IOrderedDelivery,
    IQueuedDelivery,
    IReceiptOrigins,
    ITelegramReferences,
    ItemData,
)
from src.modules.downloads.app.access import DownloadAccess
from src.modules.downloads.app.artifact_retention import (
    DownloadArtifactRetention,
)
from src.modules.downloads.app.cached import CachedDownloads
from src.modules.downloads.app.coalescing import TransferCoalescing
from src.modules.downloads.app.commands import Commands
from src.modules.downloads.app.dispatch import DownloadDelivery
from src.modules.downloads.app.jobs import JobService
from src.modules.downloads.app.playlist_transfer import PlaylistTransfer
from src.modules.downloads.app.queries import DownloadQueries
from src.modules.downloads.app.spotify_collections import SpotifyCollections
from src.modules.downloads.app.worker import Worker
from src.modules.downloads.infra.membership import DownloadMembershipGateway
from src.modules.downloads.infra.mysql import JobRepository
from src.modules.downloads.interfaces import (
    ICachedMedia,
    IDownloadAccess,
    IDownloadCommands,
    IDownloadMembership,
    IDownloadQueries,
    IDownloadWorker,
    JobData,
    Jobs,
)
from src.modules.downloads.tasks.schedulers import (
    CleanArtifacts,
    Download,
    PersonalCollectionTask,
    PrepareCachedDownload,
    PrepareDownload,
    Recover,
    RecoverPreparedDelivery,
    RecoverTransferFollowers,
    ReleaseTransferFollowers,
    SendPreparedDownload,
    SendReferencedDownload,
    SpotifyCollectionTask,
)
from src.modules.messaging.inbox.public import IInbox
from src.modules.messaging.outbox.public import IOutbox
from src.modules.sources.interfaces import ISourceMetadata, ISourceTransfers
from src.modules.storage.interfaces import (
    IArtifactActivity,
    IArtifactArchive,
    IArtifactCleanup,
    IArtifactRestore,
    IArtifactRetention,
    ICollectionArtifacts,
    IPlaylistArtifacts,
)


class DownloadProvider(Provider):
    scope = Scope.REQUEST
    access = provide(DownloadAccess, provides=IDownloadAccess)

    @provide(scope=Scope.APP, provides=IDownloadMembership)
    async def membership(
        self, config: Runtime
    ) -> AsyncIterator[DownloadMembershipGateway]:
        async with httpx.AsyncClient(
            trust_env=False,
            follow_redirects=False,
            timeout=httpx.Timeout(5, connect=1, pool=1),
            limits=httpx.Limits(
                max_connections=8, max_keepalive_connections=8
            ),
        ) as client:
            yield DownloadMembershipGateway(client, config)

    coalescing = provide(TransferCoalescing)
    release_followers = provide(ReleaseTransferFollowers)
    recover_followers = provide(RecoverTransferFollowers)
    cached_media_contract = alias(CachedDownloads, provides=ICachedMedia)
    repository = provide(JobRepository)
    spotify_collections = provide(SpotifyCollections)
    spotify_task = provide(SpotifyCollectionTask)
    personal_task = provide(PersonalCollectionTask)
    data_contract = alias(JobRepository, provides=JobData)
    artifact_retention = provide(
        DownloadArtifactRetention, provides=IArtifactRetention
    )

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

    dispatch = provide(DownloadDelivery)
    prepare_download = provide(PrepareDownload)
    prepare_cached = provide(PrepareCachedDownload)
    send_prepared = provide(SendPreparedDownload)
    send_referenced = provide(SendReferencedDownload)
    recover_delivery = provide(RecoverPreparedDelivery)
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
        references: ITelegramReferences,
        coalescing: TransferCoalescing,
    ) -> Commands:
        return Commands(
            jobs,
            quotas,
            settings.max_bytes,
            sources,
            outbox,
            settings,
            references,
            coalescing,
        )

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
        references: ITelegramReferences,
        queued: IQueuedDelivery,
        activity: IArtifactActivity,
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
            references,
            queued,
            activity,
        )
