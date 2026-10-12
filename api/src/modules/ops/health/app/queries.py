from src.modules.ops.health.interfaces import Dependencies


class HealthQueries:
    def __init__(self, dependencies: Dependencies):
        self.dependencies = dependencies

    async def ready(self) -> bool:
        ready = await self.dependencies.ready()
        return ready
