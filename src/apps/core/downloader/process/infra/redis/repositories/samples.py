from datetime import timedelta

from papilio.infra.redis.client import RedisClient, resolve
from pydantic import TypeAdapter, ValidationError
from redis.exceptions import ConnectionError, OutOfMemoryError, TimeoutError

from src.apps.core.downloader.process.domain.results.samples import (
    TransferProgress,
)


class ProcessSamples:
    prefix = "downloader:process:v1"
    schema = TypeAdapter(TransferProgress)

    def __init__(self, redis: RedisClient | None) -> None:
        self.redis = redis

    async def find(self, download_id: int) -> TransferProgress | None:
        """Read one short-lived observation when Redis is reachable.

        Args:
            download_id: Owning job identity.
        Returns:
            Cached sample or None when absent or unavailable.
        """
        sample = None
        if self.redis is not None:
            try:
                value = await resolve(
                    self.redis.client.get(self._key(download_id))
                )
                if value is not None:
                    sample = self.schema.validate_json(value)
            except (ConnectionError, TimeoutError, ValidationError):
                pass
        return sample

    async def save(
        self, download_id: int, sample: TransferProgress, *, ttl: timedelta
    ) -> None:
        """Cache the latest sample when Redis is reachable.

        Args:
            download_id: Owning job identity.
            sample: Latest observed byte counters, rates and time.
            ttl: Requested lifetime of this snapshot.
        Returns:
            None.
        """
        if self.redis is not None:
            try:
                await resolve(
                    self.redis.client.set(
                        self._key(download_id),
                        self.schema.dump_json(sample),
                        ex=ttl,
                    )
                )
            except (ConnectionError, TimeoutError, OutOfMemoryError):
                pass

    async def delete(self, download_id: int) -> None:
        """Remove observations for a file that has stopped transferring.

        Args:
            download_id: Owning job identity.
        Returns:
            None.
        """
        if self.redis is not None:
            try:
                await resolve(self.redis.client.delete(self._key(download_id)))
            except (ConnectionError, TimeoutError):
                pass

    @classmethod
    def _key(cls, download_id: int) -> str:
        return f"{cls.prefix}:{download_id}"
