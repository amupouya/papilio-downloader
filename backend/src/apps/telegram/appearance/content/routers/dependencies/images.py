from collections.abc import AsyncIterator

from dishka.integrations.fastapi import FromDishka, inject
from papilio.types.aliases import IdType

from src.apps.core.storage.files.app.interfaces.downloads import IFileDownload
from src.apps.core.storage.files.domain.results.downloads import FileDownload

from ...app.interfaces.images import ITelegramImages


@inject
async def open_image(
    bot_id: IdType,
    file_id: IdType,
    images: FromDishka[ITelegramImages],
    downloads: FromDishka[IFileDownload],
) -> AsyncIterator[FileDownload]:
    """Authorize the image before opening a response-owned storage stream."""
    await images.require(bot_id, file_id)
    async with downloads.open(file_id) as download:
        yield download
