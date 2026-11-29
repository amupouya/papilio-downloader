from papilio.infra.redis.client import RedisClient, resolve
from pydantic import ValidationError
from redis.exceptions import RedisError

from ....domain.models.records import MiniAppAppearanceModel


class MiniAppAppearanceCache:
    key_prefix = "downloader:telegram:mini-app-appearance:v1:"

    def __init__(self, redis: RedisClient | None) -> None:
        self.redis = redis

    async def find(self, bot_id: int) -> MiniAppAppearanceModel | None:
        """Read a cached appearance by bot ID. Treat Redis errors as misses.

        Args:
            bot_id: Local bot ID.

        Returns:
            A valid cached record, or None when it cannot be read.
        """
        record = None
        if self.redis is not None:
            try:
                key = self.key_prefix + str(bot_id)
                result = await resolve(self.redis.client.get(key))
                if result is not None:
                    record = MiniAppAppearanceModel.model_validate_json(result)
            except (RedisError, ValidationError):
                pass
        return record

    async def store(self, record: MiniAppAppearanceModel, ttl: int) -> None:
        """Cache a saved appearance if Redis is available.

        Args:
            record: Authoritative appearance.
            ttl: Retention in seconds.
        """
        if self.redis is not None:
            try:
                key = self.key_prefix + str(record.id)
                await resolve(
                    self.redis.client.set(
                        key, record.model_dump_json(), ex=ttl
                    )
                )
            except RedisError:
                pass

    async def forget(self, bot_id: int) -> None:
        """Evict the appearance for a bot after its write commits.

        Args:
            bot_id: Local bot ID.
        """
        if self.redis is not None:
            try:
                await resolve(
                    self.redis.client.delete(self.key_prefix + str(bot_id))
                )
            except RedisError:
                pass
