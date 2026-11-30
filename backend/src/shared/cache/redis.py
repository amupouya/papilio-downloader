from papilio.infra.redis.client import RedisClient, resolve
from pydantic import BaseModel, ValidationError
from redis.exceptions import RedisError


class RedisRecordCache[Record: BaseModel]:
    """Store typed records by an internal identity in a distinct namespace."""

    def __init__(
        self, redis: RedisClient | None, prefix: str, model: type[Record]
    ) -> None:
        self.redis = redis
        self.prefix = prefix
        self.model = model

    async def find(self, id: int) -> Record | None:
        """Return a decoded record or a miss if Redis cannot supply one."""
        record = None
        if self.redis is not None:
            try:
                value = await resolve(
                    self.redis.client.get(self.prefix + str(id))
                )
                if value is not None:
                    record = self.model.model_validate_json(value)
            except (ValidationError, RedisError):
                pass
        return record

    async def store(self, id: int, record: Record, ttl: int) -> None:
        """Write the materialized record for the caller's TTL in seconds."""
        if self.redis is not None:
            try:
                await resolve(
                    self.redis.client.set(
                        self.prefix + str(id), record.model_dump_json(), ex=ttl
                    )
                )
            except RedisError:
                pass

    async def forget(self, id: int) -> None:
        """Evict an identity without making Redis a dependency for writes."""
        if self.redis is not None:
            try:
                await resolve(self.redis.client.delete(self.prefix + str(id)))
            except RedisError:
                pass
