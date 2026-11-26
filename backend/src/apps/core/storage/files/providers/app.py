"""APP-scoped capability dependencies."""

from collections.abc import AsyncIterator
from pathlib import Path

from anyio import Path as AsyncPath
from dishka import Provider, Scope, provide
from papilio.core.config import StorageConfig

from src.apps.core.storage.files.app.executions.downloads import (
    FileDownloadExecution,
)
from src.apps.core.storage.files.app.executions.uploads import (
    FileUploadExecution,
)
from src.apps.core.storage.files.app.interfaces.downloads import (
    IFileDownload,
    IFileDownloadExecution,
    IStoredFileReader,
)
from src.apps.core.storage.files.app.interfaces.local import ILocalFileStorage
from src.apps.core.storage.files.app.interfaces.multipart import IS3Multipart
from src.apps.core.storage.files.app.interfaces.s3 import IS3FileStorage
from src.apps.core.storage.files.app.interfaces.uploads import (
    IFileStager,
    IFileUpload,
    IFileUploadExecution,
    IStreamingFileUpload,
)
from src.apps.core.storage.files.app.pipelines.downloads import (
    FileDownloadPipeline,
)
from src.apps.core.storage.files.app.pipelines.streaming import (
    StreamingFileUpload,
)
from src.apps.core.storage.files.app.pipelines.uploads import (
    FileUploadPipeline,
)
from src.apps.core.storage.files.infra.content.reader import XORFileReader
from src.apps.core.storage.files.infra.content.staging import FileStager
from src.apps.core.storage.files.infra.local.storage import LocalFileStorage
from src.apps.core.storage.files.infra.s3.client import S3Clients
from src.apps.core.storage.files.infra.s3.multipart import S3Multipart
from src.apps.core.storage.files.infra.s3.storage import S3FileStorage


class StorageFileAppProvider(Provider):
    scope = Scope.APP

    s3 = provide(S3FileStorage, provides=IS3FileStorage, scope=Scope.APP)
    multipart = provide(S3Multipart, provides=IS3Multipart)
    streaming = provide(StreamingFileUpload, provides=IStreamingFileUpload)
    upload_execution = provide(
        FileUploadExecution, provides=IFileUploadExecution, scope=Scope.APP
    )
    upload = provide(FileUploadPipeline, provides=IFileUpload, scope=Scope.APP)
    download_execution = provide(
        FileDownloadExecution, provides=IFileDownloadExecution, scope=Scope.APP
    )
    download = provide(
        FileDownloadPipeline, provides=IFileDownload, scope=Scope.APP
    )

    @provide(scope=Scope.APP)
    async def s3_clients(self) -> AsyncIterator[S3Clients]:
        """Keep SDK connections open for the application lifetime."""
        async with S3Clients() as clients:
            yield clients

    @provide(scope=Scope.APP, provides=ILocalFileStorage)
    def local(self, config: StorageConfig) -> LocalFileStorage:
        """Bind local publication to the configured destination directory.

        Args:
            config: Native filesystem settings for this application.

        Returns:
            One shared adapter; files and streams remain operation-owned.
        """
        result = LocalFileStorage(root=Path(config.path))
        return result

    @provide(scope=Scope.APP)
    def read_stored(self) -> IStoredFileReader:
        """Bind the masked-byte reader to the download port."""
        return XORFileReader

    @provide(scope=Scope.APP)
    async def stager(self, config: StorageConfig) -> IFileStager:
        """Prepare the staging parent for the file stager.

        Args:
            config: Native settings containing the temporary parent path.

        Returns:
            One shared stager; each operation owns its temporary child.

        Raises:
            OSError: The configured temporary parent cannot be created.
        """
        directory = Path(config.temp_dir)
        await AsyncPath(directory).mkdir(parents=True, exist_ok=True)
        result = FileStager(directory=directory)
        return result
