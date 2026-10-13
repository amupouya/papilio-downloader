from papilio.infra.db.table import BaseTable
from sqlalchemy import Index, UniqueConstraint

from src.modules.playlists.domain.models import (
    PlaylistGuardModel,
    PlaylistModel,
)


class PlaylistGuardTable(PlaylistGuardModel, BaseTable, table=True):
    pass


class PlaylistTable(PlaylistModel, BaseTable, table=True):
    __table_args__ = (
        UniqueConstraint(
            "owner_id", "request_key", name="uq_playlist_request"
        ),
        Index("ix_playlist_owner", "owner_id", "deleted"),
    )
