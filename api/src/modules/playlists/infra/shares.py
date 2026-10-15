from papilio.infra.db.repositories.backends.mysql import MySQLRepository
from sqlalchemy import column, select
from sqlmodel import col

from src.modules.playlists.domain.shares import PlaylistShareModel
from src.modules.playlists.infra.tables import PlaylistShareTable


class ShareRepository(MySQLRepository[PlaylistShareModel]):
    table = PlaylistShareTable

    async def get(self, id: str) -> PlaylistShareModel | None:
        result = await self.uow.execute(
            select(self.table)
            .where(col(self.table.playlist_id) == id)
            .with_for_update()
            .execution_options(populate_existing=True)
        )
        share = result.scalar_one_or_none()
        return share

    async def by_token(
        self, token: str, lock: bool = True
    ) -> PlaylistShareModel | None:
        statement = (
            select(self.table)
            .where(
                col(self.table.token) == token,
                col(self.table.revoked).is_(False),
            )
            .execution_options(populate_existing=True)
        )
        if lock:
            statement = statement.with_for_update()
        result = await self.uow.execute(statement)
        share = result.scalar_one_or_none()
        return share

    async def save(self, share: PlaylistShareModel) -> None:
        await self.upsert(
            share,
            update_columns=[
                column("token"),
                column("allow_add"),
                column("revoked"),
            ],
        )
