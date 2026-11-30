from collections.abc import Sequence
from typing import Protocol

from papilio.schemas.results import PagedType

from src.apps.telegram.audience.promotions.domain.dtos.records import (
    PromotionPage,
    PromotionPatch,
    PromotionWrite,
)
from src.apps.telegram.audience.promotions.domain.models.records import (
    TelegramPromotionModel,
)
from src.apps.telegram.audience.promotions.domain.results.channels import (
    PromotionChannel,
)
from src.apps.telegram.connections.bots.domain.results.accounts import (
    TelegramBotAccess,
)


class IPromotionReaderService(Protocol):
    async def list(
        self, bot_id: int, query: PromotionPage
    ) -> PagedType[TelegramPromotionModel]: ...

    async def get(self, bot_id: int, id: int) -> TelegramPromotionModel: ...

    async def active(
        self, bot_id: int
    ) -> Sequence[TelegramPromotionModel]: ...

    async def find_channel(
        self, bot_id: int, chat_id: int
    ) -> TelegramPromotionModel | None: ...


class ITelegramPromotions(Protocol):
    async def save(
        self, bot_id: int, data: PromotionWrite
    ) -> TelegramPromotionModel: ...

    async def change(
        self, bot_id: int, id: int, data: PromotionPatch
    ) -> TelegramPromotionModel: ...


class IPromotionRecords(Protocol):
    async def page(
        self, bot_id: int, *, limit: int, offset: int
    ) -> PagedType[TelegramPromotionModel]: ...

    async def owned(
        self, bot_id: int, id: int
    ) -> TelegramPromotionModel | None: ...

    async def active(
        self, bot_id: int
    ) -> Sequence[TelegramPromotionModel]: ...

    async def find_channel(
        self, bot_id: int, chat_id: int
    ) -> TelegramPromotionModel | None: ...

    async def save(
        self, row: TelegramPromotionModel, *, data: PromotionPatch
    ) -> TelegramPromotionModel: ...

    async def change(
        self, bot_id: int, id: int, data: PromotionPatch
    ) -> TelegramPromotionModel | None: ...


class IPromotionChannels(Protocol):
    async def resolve(
        self, access: TelegramBotAccess, username: str
    ) -> PromotionChannel: ...

    async def require_admin(
        self, access: TelegramBotAccess, chat_id: int
    ) -> None: ...
