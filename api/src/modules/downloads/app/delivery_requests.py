"""Build delivery intents only from the claimed job and verified artifacts."""

from uuid import UUID

from downloader_contracts.api import DeliveryRequest
from downloader_contracts.quality import DownloadProfile
from src.modules.delivery.domain.references import TelegramArtifact
from src.modules.downloads.domain.records import JobRecord
from src.modules.sources.domain.artifacts import SourceFile, SourceMember
from src.modules.storage.interfaces import StoredMember


def delivery_requests(
    job: JobRecord,
    file: SourceFile,
    members: tuple[StoredMember, ...],
    references: tuple[TelegramArtifact, ...],
) -> tuple[DeliveryRequest, ...]:
    if job.token is None:
        raise ValueError("missing_artifact_token")
    if members:
        return tuple(
            DeliveryRequest(
                id=UUID(job.id),
                token=UUID(job.token),
                owner_id=job.owner_id,
                profile=DownloadProfile(job.profile),
                public_cache=file.public,
                cache_url=job.url if job.playlist is None else None,
                filename=m.filename,
                bytes=m.bytes,
                item_index=m.index,
                total_items=len(members),
                origin_url=job.playlist.urls[m.index]
                if job.playlist
                else job.url,
                source_url=file.members[m.index].source_url or file.source_url,
                media=file.members[m.index].media or file.media,
                telegram_file_id=references[m.index].file_id
                if references
                else None,
                sha256=references[m.index].sha256 if references else None,
            )
            for m in members
        )
    return (
        DeliveryRequest(
            id=UUID(job.id),
            token=UUID(job.token),
            owner_id=job.owner_id,
            profile=DownloadProfile(job.profile),
            public_cache=file.public,
            cache_url=job.url if job.playlist is None else None,
            filename=job.filename,
            bytes=job.bytes,
            source_url=job.source_url,
            origin_url=job.url,
            media=file.media,
            telegram_file_id=references[0].file_id if references else None,
            sha256=references[0].sha256 if references else None,
        ),
    )


def cached_artifacts(
    references: tuple[TelegramArtifact, ...],
) -> tuple[SourceFile, tuple[StoredMember, ...]]:
    if not references:
        raise ValueError("missing_telegram_reference")
    main = references[0]
    members = (
        tuple(
            StoredMember(i, r.filename, r.bytes)
            for i, r in enumerate(references)
        )
        if len(references) > 1
        else ()
    )
    file = SourceFile(
        sum(r.bytes for r in references),
        main.filename,
        main.source_url,
        media=main.media,
        members=tuple(
            SourceMember(str(i), r.filename, r.bytes, r.source_url, r.media)
            for i, r in enumerate(references)
        )
        if members
        else (),
    )
    return file, members
