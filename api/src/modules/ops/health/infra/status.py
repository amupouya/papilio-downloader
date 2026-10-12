from papilio.infra.db.repositories.backends.mysql import MySQLReader
from papilio.infra.db.uow import MySQLUnitOfWork
from papilio.infra.redis.client import RedisClient
from sqlalchemy import select


class DependencyStatus(MySQLReader):
    def __init__(self, uow: MySQLUnitOfWork, redis: RedisClient):
        super().__init__(uow)
        self.redis = redis

    async def ready(self) -> bool:
        try:
            await self.uow.execute(select(1))
            ready = await self.redis.ping()
            return ready
        except Exception:
            return False
