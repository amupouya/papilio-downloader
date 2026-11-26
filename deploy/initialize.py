"""Select local storage on a fresh installation after migrations."""

from asyncio import run

from src.apps.core.storage.configs.app.interfaces.services import (
    IStorageConfigService,
)
from src.apps.core.storage.configs.domain.dtos.storage import (
    StorageConfigWrite,
)
from src.apps.core.storage.configs.domain.enums.backends import StorageBackend
from src.bootstrap.cli import load


async def initialize() -> None:
    """Set the first backend while retaining any existing selection."""
    container = load().container
    try:
        async with container() as scope:
            settings = await scope.get(IStorageConfigService)
            if await settings.find_backend() is None:
                await settings.save(
                    StorageConfigWrite(backend=StorageBackend.LOCAL)
                )
    finally:
        await container.close()


if __name__ == "__main__":
    run(initialize())
