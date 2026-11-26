"""Bounded reads of per-profile download totals."""

from papilio.schemas.inputs import BaseDTO
from papilio.types.aliases import ListIdType


class UserTotalsBatch(BaseDTO):
    profile_ids: ListIdType
