"""Select local storage only when a fresh deployment has no destination."""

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
    """Apply the initial selection through the native storage service.

    Args:
        None.
    Returns:
        None. An existing selection is not changed.
    """
    container = load().container
    try:
        async with container() as scope:
            storage = await scope.get(IStorageConfigService)
            if await storage.find_backend() is None:
                await storage.save(
                    StorageConfigWrite(backend=StorageBackend.LOCAL)
                )
    finally:
        await container.close()


if __name__ == "__main__":
    run(initialize())
