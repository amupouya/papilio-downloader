"""Native profile persistence keyed by the Telegram user identity."""

from papilio.infra.db.repositories.backends.postgresql import (
    PGPersistenceRepository,
)
from papilio.infra.db.tools.read import fetch_page
from papilio.schemas.results import PagedType
from papilio.types.constants import INT64_MAX
from sqlalchemy import false, func, or_, select
from sqlmodel import col

from src.apps.core.users.profiles.domain.models.db import UserProfileModel

from ..tables import UserProfileTable

ARABIC_NAME_LETTERS = "يىك"
PERSIAN_NAME_LETTERS = "ییک"
NAME_TRANSLATION = str.maketrans(ARABIC_NAME_LETTERS, PERSIAN_NAME_LETTERS)


class UserProfileRepository(PGPersistenceRepository[UserProfileModel]):
    table = UserProfileTable

    async def find_by_telegram_id(
        self, telegram_user_id: int
    ) -> UserProfileModel | None:
        """Return the profile for an exact Telegram ID, if registered."""
        profile = await self.get_one(
            col(self.table.telegram_user_id) == telegram_user_id
        )
        return profile

    async def search(
        self,
        *,
        q: str,
        telegram_user_id: int | None,
        limit: int,
        offset: int,
    ) -> PagedType[UserProfileModel]:
        """Page matches by name, username or either exact numeric ID.

        Args:
            q: Literal search, with leading @ restricting it to username.
            telegram_user_id: Optional exact Telegram ID filter.
            limit: Maximum number of returned rows.
            offset: Number of matching rows to skip.

        Returns:
            Matches in ascending ID order and their total before paging.
        """
        table = self.table
        stmt = select(table).order_by(col(table.id))
        if telegram_user_id is not None:
            stmt = stmt.where(col(table.telegram_user_id) == telegram_user_id)
        if q.startswith("@"):
            username = q[1:]
            stmt = stmt.where(
                col(table.username).icontains(username, autoescape=True)
                if username
                else false()
            )
        elif q.isdecimal():
            identity = int(q)
            stmt = stmt.where(
                or_(
                    col(table.id) == identity,
                    col(table.telegram_user_id) == identity,
                )
                if identity <= INT64_MAX
                else false()
            )
        elif q:
            full_name = func.translate(
                func.concat(col(table.first_name), " ", col(table.last_name)),
                ARABIC_NAME_LETTERS,
                PERSIAN_NAME_LETTERS,
            )
            stmt = stmt.where(
                or_(
                    full_name.icontains(
                        q.translate(NAME_TRANSLATION), autoescape=True
                    ),
                    col(table.username).icontains(q, autoescape=True),
                )
            )
        page = await fetch_page(self.uow, stmt, limit=limit, offset=offset)
        return page

    async def save_observation(
        self, data: UserProfileModel
    ) -> UserProfileModel:
        """Insert or update the observed profile without replacing its ID.

        Args:
            data: Telegram identity, profile fields and any observed start.

        Returns:
            The current profile with its original ID and creation time.
        """
        columns = UserProfileTable.__table__.c
        profile = await self.upsert(
            data,
            conflict_columns=[columns.telegram_user_id],
            update_columns=[
                columns.first_name,
                columns.last_name,
                columns.username,
            ],
            changes={
                columns.last_started_at: func.greatest(
                    columns.last_started_at, data.last_started_at
                ),
                columns.updated_at: func.current_timestamp(),
            },
        )
        return profile
