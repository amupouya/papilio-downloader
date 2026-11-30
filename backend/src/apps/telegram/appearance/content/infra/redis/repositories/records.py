from papilio.infra.redis.client import RedisClient, resolve
from pydantic import ValidationError
from redis.exceptions import RedisError

from ....domain.dtos.snapshots import TelegramContentSnapshot


class TelegramContentCache:
    prefix = "downloader:telegram:content:v1:"

    def __init__(self, redis: RedisClient | None) -> None:
        self.redis = redis

    async def find(self, bot_id: int) -> TelegramContentSnapshot | None:
        record = None
        if self.redis is not None:
            try:
                result = await resolve(
                    self.redis.client.get(self.prefix + str(bot_id))
                )
                if result is not None:
                    record = TelegramContentSnapshot.model_validate_json(
                        result
                    )
            except (RedisError, ValidationError):
                pass
        return record

    async def store(
        self, bot_id: int, record: TelegramContentSnapshot, ttl: int
    ) -> None:
        if self.redis is not None:
            try:
                await resolve(
                    self.redis.client.set(
                        self.prefix + str(bot_id),
                        record.model_dump_json(),
                        ex=ttl,
                    )
                )
            except RedisError:
                pass

    async def forget(self, bot_id: int) -> None:
        if self.redis is not None:
            try:
                await resolve(
                    self.redis.client.delete(self.prefix + str(bot_id))
                )
            except RedisError:
                pass
