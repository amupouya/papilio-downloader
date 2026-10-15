from papilio.infra.db.table import BaseTable
from sqlalchemy import Index, UniqueConstraint

from src.modules.playlists.domain.models import (
    PlaylistGuardModel,
    PlaylistModel,
)
from src.modules.playlists.domain.shares import PlaylistShareModel


class PlaylistGuardTable(PlaylistGuardModel, BaseTable, table=True):
    pass


class PlaylistTable(PlaylistModel, BaseTable, table=True):
    __table_args__ = (
        UniqueConstraint(
            "owner_id", "request_key", name="uq_playlist_request"
        ),
        Index("ix_playlist_owner", "owner_id", "deleted"),
    )


class PlaylistShareTable(PlaylistShareModel, BaseTable, table=True):
    __table_args__ = (
        UniqueConstraint("token", name="uq_playlist_share_token"),
    )
