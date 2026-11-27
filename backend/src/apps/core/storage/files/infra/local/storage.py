"""Local content publication using native bounded file I/O."""

import errno
from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager
from pathlib import Path

from anyio import Path as AsyncPath
from anyio import TemporaryDirectory
from anyio.abc import ByteReceiveStream
from anyio.streams.file import FileReadStream
from papilio.infra.files.reader import FileReader
from papilio.infra.files.writer import FileWriter

from src.apps.core.storage.files.domain.results.staging import StagedFile

CHUNK_SIZE = 1024 * 1024


class LocalFileStorage:
    def __init__(self, *, root: Path) -> None:
        """Bind the local destination without opening filesystem resources.

        Args:
            root: Configured local storage directory; save resolves it to an
                absolute path. Existing downloads retain their recorded path.
        Returns:
            None.
        """
        self.root = root
        self.reader = FileReader()
        self.writer = FileWriter()

    async def save(self, data: StagedFile) -> Path:
        """Publish the complete encrypted file atomically.

        Args:
            data: Trusted FileStager output with an application-owned key.
                The caller retains its context and keeps its bytes unchanged.
        Returns:
            Absolute path below the storage root. The source is preserved.
            Only the owned temporary copy is cleaned on failure/cancellation.
            Publication is separate from any subsequent database transaction.
        Raises:
            FileExistsError: The final path exists and is never overwritten.
            OSError: Copy/size verification/publication fails. The filesystem
                must support hard links for atomic no-replace publication.
        """
        destination = await self.save_if_absent(data)
        if destination is None:
            root = Path(await AsyncPath(self.root).resolve())
            path = root / data.storage_key
            raise FileExistsError(errno.EEXIST, "File exists", str(path))
        return destination

    async def save_if_absent(self, data: StagedFile) -> Path | None:
        """Publish the prepared ciphertext without replacing an existing path.

        Args:
            data: Trusted staged output; caller owns its unchanged source.
        Returns:
            Absolute newly published path, or None if the destination exists.
            Existing bytes are never adopted, replaced or deleted.
        Raises:
            OSError: Source, copy, size and directory errors propagate.
        """
        root = Path(await AsyncPath(self.root).resolve())
        destination = root / data.storage_key
        directory = destination.parent
        await AsyncPath(directory).mkdir(parents=True, exist_ok=True)
        if (await AsyncPath(data.path).stat()).st_size != data.size_bytes:
            raise OSError(
                "Prepared file size changed during local publication"
            )
        published = destination
        try:
            await AsyncPath(destination).hardlink_to(data.path)
        except FileExistsError:
            published = None
        except OSError as error:
            if error.errno != errno.EXDEV:
                raise
            published = await self._copy_and_publish(data, destination)
        return published

    async def _copy_and_publish(
        self, data: StagedFile, destination: Path
    ) -> Path | None:
        published = destination
        async with TemporaryDirectory(
            prefix=".upload-", dir=str(destination.parent)
        ) as temp:
            temporary = Path(temp) / "content"
            async with self.reader.open_bytes(data.path) as source:
                copied = await self.writer.write_stream(
                    temporary,
                    self.reader.chunks(source, CHUNK_SIZE),
                    mode="xb",
                )
            if copied != data.size_bytes:
                raise OSError("Prepared file size changed during local copy")
            try:
                await AsyncPath(destination).hardlink_to(temporary)
            except FileExistsError:
                published = None
        return published

    @asynccontextmanager
    async def open(
        self, storage_key: Path
    ) -> AsyncGenerator[ByteReceiveStream]:
        """Read the original stored path without loading the whole file.

        Args:
            storage_key: Trusted original metadata path, including an old
                destination after a root/backend change; not external input.
        Returns:
            A scoped native stream from byte zero. Its caller requests bounded
            receive sizes; native cleanup closes the file on context exit.
        Raises:
            OSError: The stored path cannot be opened.
            BrokenResourceError: A native stream read fails.
        """
        async with await FileReadStream.from_path(storage_key) as source:
            yield source
