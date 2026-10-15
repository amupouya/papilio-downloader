from dataclasses import asdict
from typing import Protocol
from uuid import uuid4

from papilio.infra.db.tools.decorators import transactional

from downloader_contracts.playlists import (
    PlaylistShareUpdate,
    PlaylistShareView,
    PlaylistView,
    SharedPlaylistView,
)
from src.modules.downloads.interfaces import (
    IDownloadCommands,
    JobRecord,
    PlaylistInput,
)
from src.modules.downloads.public import publish_admission
from src.modules.messaging.outbox.public import IOutbox
from src.modules.playlists.domain.records import PlaylistRejected
from src.modules.playlists.domain.shares import PlaylistShareModel
from src.modules.playlists.interfaces import (
    IPlaylists,
    PlaylistShareData,
    PlaylistShareRecord,
)


class IPlaylistSharing(Protocol):
    async def publish(
        self, owner: int, id: str, body: PlaylistShareUpdate
    ) -> PlaylistShareView: ...
    async def revoke(self, owner: int, id: str) -> None: ...
    async def view(self, actor: int, token: str) -> SharedPlaylistView: ...
    async def add(
        self, actor: int, token: str, revision: int, urls: tuple[str, ...]
    ) -> SharedPlaylistView: ...
    async def download(
        self,
        actor: int,
        token: str,
        revision: int,
        key: str,
        message_id: int | None,
    ) -> JobRecord: ...


class PlaylistSharing:
    def __init__(
        self,
        repository: PlaylistShareData,
        playlists: IPlaylists,
        downloads: IDownloadCommands,
        outbox: IOutbox,
    ):
        self.repository = repository
        self.playlists = playlists
        self.downloads, self.outbox = downloads, outbox

    @transactional
    async def publish(
        self, owner: int, id: str, body: PlaylistShareUpdate
    ) -> PlaylistShareView:
        await self.playlists.get(owner, id)
        previous = await self.repository.get(id)
        token = (
            previous.token
            if previous is not None and not previous.revoked
            else uuid4().hex
        )
        share = PlaylistShareModel(
            playlist_id=id,
            owner_id=owner,
            token=token,
            allow_add=body.allow_add,
            revoked=False,
        )
        await self.repository.save(share)
        return PlaylistShareView(token=token, allow_add=body.allow_add)

    @transactional
    async def revoke(self, owner: int, id: str) -> None:
        await self.playlists.get(owner, id)
        share = await self.repository.get(id)
        if share is not None:
            revoked = PlaylistShareModel(
                playlist_id=share.playlist_id,
                owner_id=share.owner_id,
                token=share.token,
                allow_add=share.allow_add,
                revoked=True,
            )
            await self.repository.save(revoked)

    async def active(self, actor: int, token: str) -> PlaylistShareRecord:
        candidate = await self.repository.by_token(token, lock=False)
        if actor <= 0 or candidate is None:
            raise PlaylistRejected("playlist_not_found")
        await self.playlists.get(candidate.owner_id, candidate.playlist_id)
        share = await self.repository.by_token(token)
        if share is None:
            raise PlaylistRejected("playlist_not_found")
        return share

    @transactional
    async def view(self, actor: int, token: str) -> SharedPlaylistView:
        share = await self.active(actor, token)
        playlist = await self.playlists.get(share.owner_id, share.playlist_id)
        return SharedPlaylistView(
            playlist=PlaylistView.model_validate(asdict(playlist)),
            can_add=share.allow_add,
        )

    @transactional
    async def add(
        self, actor: int, token: str, revision: int, urls: tuple[str, ...]
    ) -> SharedPlaylistView:
        share = await self.active(actor, token)
        if not share.allow_add:
            raise PlaylistRejected("playlist_add_forbidden")
        playlist = await self.playlists.add(
            share.owner_id, share.playlist_id, revision, urls
        )
        return SharedPlaylistView(
            playlist=PlaylistView.model_validate(asdict(playlist)),
            can_add=True,
        )

    @publish_admission
    @transactional
    async def download(
        self,
        actor: int,
        token: str,
        revision: int,
        key: str,
        message_id: int | None,
    ) -> JobRecord:
        previous = await self.downloads.find_request(actor, key)
        share = await self.active(actor, token)
        if previous is not None:
            if (
                previous.playlist is None
                or previous.playlist.id != share.playlist_id
                or previous.playlist.revision != revision
            ):
                raise PlaylistRejected("idempotency_conflict")
            return previous
        playlist = await self.playlists.get(share.owner_id, share.playlist_id)
        if playlist.revision != revision:
            raise PlaylistRejected("playlist_changed")
        if not playlist.urls:
            raise PlaylistRejected("playlist_empty")
        snapshot = PlaylistInput(
            playlist.id, playlist.title, playlist.revision, playlist.urls
        )
        result = await self.downloads.admit_playlist(
            actor, key, snapshot, message_id
        )
        return result
