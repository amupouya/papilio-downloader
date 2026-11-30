"""Bounded selections of registered bot profiles."""

from papilio.schemas.inputs import BaseDTO
from papilio.types.aliases import IdType, ListIdType, PageType, PerPageType
from pydantic import Field


class UserProfilePage(BaseDTO):
    page: PageType = 1
    per_page: PerPageType = 20


class UserProfileBatch(BaseDTO):
    ids: ListIdType


class UserProfileSearch(UserProfilePage):
    q: str | None = Field(default=None, max_length=255)
    telegram_user_id: IdType | None = None
