from src.apps.telegram.connections.bot_api.app.interfaces.cache import (
    IBotAPISettingsCache,
)
from src.apps.telegram.connections.bot_api.app.interfaces.credentials import (
    IBotAPISettingsRecords,
)


class BotAPISettingsReaderService:
    ttl = 60

    def __init__(
        self, records: IBotAPISettingsRecords, cache: IBotAPISettingsCache
    ) -> None:
        self.records = records
        self.cache = cache

    async def api_id(self) -> int | None:
        """Read the saved application ID through its cache."""
        api_id = await self.cache.find()
        if api_id is None:
            api_id = await self.records.api_id()
            if api_id is not None:
                await self.cache.store(api_id, self.ttl)
        return api_id
