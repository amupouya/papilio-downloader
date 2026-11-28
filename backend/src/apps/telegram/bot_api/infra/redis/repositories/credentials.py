from papilio.infra.redis.client import RedisClient, resolve
from redis.exceptions import RedisError


class BotAPISettingsCache:
    key = "downloader:telegram:bot-api:application-id:v1"

    def __init__(self, redis: RedisClient | None) -> None:
        self.redis = redis

    async def find(self) -> int | None:
        """Read the cached application ID or treat Redis errors as misses."""
        api_id = None
        if self.redis is not None:
            try:
                value = await resolve(self.redis.client.get(self.key))
                if value is not None:
                    api_id = int(value)
            except (RedisError, ValueError):
                pass
        return api_id

    async def store(self, api_id: int, ttl: int) -> None:
        """Cache the public ID for the query's selected TTL in seconds."""
        if self.redis is not None:
            try:
                await resolve(self.redis.client.set(self.key, api_id, ex=ttl))
            except RedisError:
                pass

    async def forget(self) -> None:
        """Evict the previous ID after the authoritative write commits."""
        if self.redis is not None:
            try:
                await resolve(self.redis.client.delete(self.key))
            except RedisError:
                pass
