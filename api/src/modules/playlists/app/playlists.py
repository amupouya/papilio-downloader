from dataclasses import replace
from uuid import uuid4

from papilio.infra.db.tools.decorators import transactional

from src.modules.downloads.interfaces import (
    IDownloadCommands,
    IDownloadQueries,
    JobRecord,
    PlaylistInput,
)
from src.modules.downloads.public import publish_admission
from src.modules.messaging.outbox.public import IOutbox
from src.modules.playlists.domain.records import (
    PlaylistRecord,
    PlaylistRejected,
    append_urls,
    title_value,
)
from src.modules.playlists.interfaces import PlaylistData
from src.modules.sources.interfaces import ISourceTransfers


class Playlists:
    def __init__(
        self,
        data: PlaylistData,
        sources: ISourceTransfers,
        downloads: IDownloadCommands,
        outbox: IOutbox,
        download_queries: IDownloadQueries,
    ):
        self.data, self.sources, self.downloads = data, sources, downloads
        self.outbox = outbox
        self.download_queries = download_queries

    async def owned(
        self, owner: int, id: str, revision: int | None = None
    ) -> PlaylistRecord:
        value = await self.data.get(owner, id)
        if value is None:
            raise PlaylistRejected("playlist_not_found")
        if revision is not None and value.revision != revision:
            raise PlaylistRejected("playlist_changed")
        return value

    @transactional
    async def create(self, owner: int, key: str, title: str) -> PlaylistRecord:
        title = title_value(title)
        await self.data.gate()
        previous = await self.data.by_key(owner, key)
        if previous is not None:
            if (previous.creation_title or previous.title) != title:
                raise PlaylistRejected("idempotency_conflict")
            if previous.deleted:
                raise PlaylistRejected("playlist_not_found")
            return previous
        if len(await self.data.list(owner)) >= 20:
            raise PlaylistRejected("playlist_limit")
        value = PlaylistRecord(
            str(uuid4()), owner, title, creation_title=title
        )
        await self.data.insert(value, key)
        return value

    @transactional
    async def list(self, owner: int) -> tuple[PlaylistRecord, ...]:
        return await self.data.list(owner)

    @transactional
    async def get(self, owner: int, id: str) -> PlaylistRecord:
        return await self.owned(owner, id)

    @transactional
    async def add(
        self, owner: int, id: str, revision: int, urls: tuple[str, ...]
    ) -> PlaylistRecord:
        value = await self.owned(owner, id, revision)
        try:
            if not 1 <= len(urls) <= 50:
                raise PlaylistRejected("playlist_links_required")
            incoming = tuple(self.sources.validate(url) for url in urls)
        except PlaylistRejected:
            raise
        except ValueError:
            raise PlaylistRejected("unsafe_url") from None
        changed = replace(
            value,
            urls=append_urls(value.urls, incoming),
            revision=value.revision + 1,
        )
        await self.data.save(changed)
        return changed

    @transactional
    async def rename(
        self, owner: int, id: str, revision: int, title: str
    ) -> PlaylistRecord:
        value = await self.owned(owner, id, revision)
        changed = replace(
            value, title=title_value(title), revision=value.revision + 1
        )
        await self.data.save(changed)
        return changed

    @transactional
    async def remove(
        self, owner: int, id: str, revision: int, position: int
    ) -> PlaylistRecord:
        value = await self.owned(owner, id, revision)
        if not 0 <= position < len(value.urls):
            raise PlaylistRejected("playlist_changed")
        changed = replace(
            value,
            urls=value.urls[:position] + value.urls[position + 1 :],
            revision=value.revision + 1,
        )
        await self.data.save(changed)
        return changed

    @transactional
    async def move(
        self, owner: int, id: str, revision: int, position: int, target: int
    ) -> PlaylistRecord:
        value = await self.owned(owner, id, revision)
        if not (
            0 <= position < len(value.urls) and 0 <= target < len(value.urls)
        ):
            raise PlaylistRejected("playlist_changed")
        urls = list(value.urls)
        urls.insert(target, urls.pop(position))
        changed = replace(value, urls=tuple(urls), revision=value.revision + 1)
        await self.data.save(changed)
        return changed

    @transactional
    async def delete(self, owner: int, id: str, revision: int) -> None:
        value = await self.owned(owner, id, revision)
        await self.data.save(
            replace(value, deleted=True, revision=value.revision + 1)
        )

    @publish_admission
    @transactional
    async def download(
        self,
        owner: int,
        id: str,
        revision: int,
        key: str,
        message_id: int | None,
    ) -> JobRecord:
        previous = await self.downloads.find_request(owner, key)
        if previous is not None:
            if (
                previous.playlist is None
                or previous.playlist.id != id
                or previous.playlist.revision != revision
            ):
                raise PlaylistRejected("idempotency_conflict")
            return previous
        value = await self.owned(owner, id, revision)
        if not value.urls:
            raise PlaylistRejected("playlist_empty")
        snapshot = PlaylistInput(
            value.id, value.title, value.revision, value.urls
        )
        return await self.downloads.admit_playlist(
            owner, key, snapshot, message_id
        )

    @transactional
    async def add_library_item(
        self,
        owner: int,
        playlist_id: str,
        item_id: str,
        revision: int,
    ) -> PlaylistRecord:
        item = await self.download_queries.get(owner, item_id)
        if (
            item.status != "completed"
            or item.receipt is None
            or item.receipt <= 0
        ):
            raise PlaylistRejected("library_item_not_found")
        urls = item.playlist.urls if item.playlist is not None else (item.url,)
        return await self.add(owner, playlist_id, revision, urls)

    @publish_admission
    @transactional
    async def download_new(
        self,
        owner: int,
        id: str,
        revision: int,
        key: str,
        message_id: int | None,
    ) -> JobRecord:
        previous = await self.downloads.find_request(owner, key)
        if previous is not None:
            if (
                previous.playlist is None
                or previous.playlist.id != id
                or previous.playlist.revision != revision
            ):
                raise PlaylistRejected("idempotency_conflict")
            return previous
        value = await self.owned(owner, id, revision)
        known = set(
            await self.download_queries.known_member_urls(owner, value.urls)
        )
        urls = tuple(url for url in value.urls if url not in known)
        if not urls:
            raise PlaylistRejected("playlist_no_new_members")
        snapshot = PlaylistInput(value.id, value.title, value.revision, urls)
        result = await self.downloads.admit_playlist(
            owner, key, snapshot, message_id
        )
        return result

    @publish_admission
    @transactional
    async def retry_failed(
        self,
        owner: int,
        job_id: str,
        key: str,
        message_id: int | None,
    ) -> JobRecord:
        previous = await self.downloads.find_request(owner, key)
        original = await self.download_queries.get(owner, job_id)
        if original.playlist is None:
            raise PlaylistRejected("playlist_retry_not_available")
        if previous is not None:
            if (
                previous.playlist is None
                or previous.playlist.id != original.playlist.id
                or previous.playlist.revision != original.playlist.revision
            ):
                raise PlaylistRejected("idempotency_conflict")
            return previous
        urls = await self.download_queries.retry_members(owner, job_id)
        snapshot = PlaylistInput(
            original.playlist.id,
            original.playlist.title,
            original.playlist.revision,
            urls,
        )
        result = await self.downloads.admit_playlist(
            owner, key, snapshot, message_id
        )
        return result
