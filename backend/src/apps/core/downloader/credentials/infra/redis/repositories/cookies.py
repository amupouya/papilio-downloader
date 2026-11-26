from papilio.infra.redis.client import RedisClient, resolve
from redis.exceptions import ConnectionError, OutOfMemoryError, TimeoutError


class YouTubeCredentialCache:
    key = "downloader:credentials:youtube"

    def __init__(self, redis: RedisClient | None) -> None:
        self.redis = redis

    async def find(self) -> str | None:
        """Read the cached ciphertext, falling back on a miss or outage."""
        ciphertext = None
        if self.redis is not None:
            try:
                result = await resolve(self.redis.client.get(self.key))
                if isinstance(result, str):
                    ciphertext = result
            except (ConnectionError, TimeoutError):
                pass
        return ciphertext

    async def store(self, ciphertext: str, ttl: int) -> None:
        """Cache only encrypted bytes for the owning service's TTL."""
        if self.redis is not None:
            try:
                await resolve(
                    self.redis.client.set(self.key, ciphertext, ex=ttl)
                )
            except (ConnectionError, TimeoutError, OutOfMemoryError):
                pass

    async def forget(self) -> None:
        """Evict the YouTube credential after its replacement commits."""
        if self.redis is not None:
            try:
                await resolve(self.redis.client.delete(self.key))
            except (ConnectionError, TimeoutError):
                pass
