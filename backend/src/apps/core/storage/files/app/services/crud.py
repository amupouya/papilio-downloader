"""CRUD services for stored files and their content metadata."""

from collections.abc import Sequence

from papilio.infra.db.tools.conflicts import handle_conflicts
from papilio.infra.db.tools.decorators import transactional
from papilio.schemas.results import PagedType
from papilio.tools.checks import IDChecks

from src.apps.core.storage.configs.domain.enums.backends import StorageBackend
from src.apps.core.storage.files.app.helper.urls import FileURLs
from src.apps.core.storage.files.app.interfaces.repositories import (
    IFileContentRepository,
    IFileRepository,
)
from src.apps.core.storage.files.domain.dtos.reads import (
    FileBatchRead,
    FileList,
)
from src.apps.core.storage.files.domain.models.db import (
    FileContentModel,
    FileModel,
)


class FileService(IDChecks[FileModel]):
    entity = "File"

    def __init__(self, repo: IFileRepository) -> None:
        """Bind file metadata persistence on the owning request's UoW.

        Args:
            repo: The single native logical file repository.
        Returns:
            None.
        """
        self.repo = repo

    async def find_id_by_url(self, url: str) -> int | None:
        """Resolve a stored file URL without making a network request."""
        id = FileURLs.parse(url)
        if id is not None and await self.repo.exists_by_id(id):
            result = id
        else:
            result = None
        return result

    @transactional
    async def create(self, data: FileModel) -> FileModel:
        """Register a trusted logical reference without changing its content.

        Args:
            data: Prepared content ID, original name and MIME type. The upload
                command owns coordinated existence and authorization checks.
        Returns:
            The persisted file with native identity and timestamps.
        """
        file = await self.repo.create(data)
        return file

    @transactional
    async def create_batch(
        self, data: Sequence[FileModel]
    ) -> Sequence[FileModel]:
        """Register an app-bounded set through one native bulk path.

        Args:
            data: Trusted logical files; the caller bounds the set.
        Returns:
            Created records in unspecified native order, or none for empty
            input. The batch commits atomically or joins its caller's commit.
        """
        files = await self.repo.bulk_create(data)
        return files

    async def get_by_id(self, id: int) -> FileModel:
        """Read required metadata without loading shared content or bytes.

        Args:
            id: Internal logical file identity.
        Returns:
            The stored logical file record.
        Raises:
            NotFoundException: No file has this identity.
        """
        file = await self.repo.get_by_id(id)
        file = self._check_for_id_existence(id, file)
        return file

    async def find_by_id(self, id: int) -> FileModel | None:
        """Read optional logical file metadata.

        Args:
            id: Internal logical file identity.
        Returns:
            The stored record, or None when absent.
        """
        file = await self.repo.get_by_id(id)
        return file

    async def get_by_ids(self, data: FileBatchRead) -> Sequence[FileModel]:
        """Read a bounded identity set through one native selection.

        Args:
            data: One to 100 internal file IDs.
        Returns:
            Found records once each in unspecified order, omitting misses.
        """
        files = await self.repo.get_by_ids(data.ids)
        return files

    async def exists_by_content_id(self, content_id: int) -> bool:
        """Check for logical references without fetching file records.

        Args:
            content_id: Internal physical content ID.
        Returns:
            Whether any logical file references the content.
        """
        referenced = await self.repo.exists_by_content_id(content_id)
        return referenced

    async def get_referenced_content_ids(
        self, content_ids: Sequence[int]
    ) -> Sequence[int]:
        """Read only referenced IDs from a caller-bounded set.

        Args:
            content_ids: Trusted candidate IDs; empty input is allowed.
        Returns:
            Used IDs once each in ascending order; empty input performs no I/O.
        """
        referenced = await self.repo.get_referenced_content_ids(content_ids)
        return referenced

    async def list(self, query: FileList) -> PagedType[FileModel]:
        """List file metadata with application-owned pagination conversion.

        Args:
            query: Native paging, exact content/MIME filters and literal
                case-insensitive original-name substring.
        Returns:
            ID-ordered files with their filtered total, even on empty pages.
            Shared content records and bytes are not loaded.
        """
        page = await self.repo.list(
            limit=query.per_page,
            offset=(query.page - 1) * query.per_page,
            content_id=query.content_id,
            original_name=query.original_name,
            mime_type=query.mime_type,
        )
        return page


class FileContentService(IDChecks[FileContentModel]):
    entity = "FileContent"

    def __init__(self, repo: IFileContentRepository) -> None:
        """Bind content persistence on the owning request's UoW.

        Args:
            repo: The single native content repository.
        Returns:
            None.
        """
        self.repo = repo

    @handle_conflicts(entity="FileContent")
    @transactional
    async def create(self, data: FileContentModel) -> FileContentModel:
        """Register trusted metadata without transferring bytes.

        Args:
            data: Prepared hash, size and original storage location.
        Returns:
            The persisted content with native identity and timestamps.
        Raises:
            ConflictException: The hash or identity already exists.
        """
        content = await self.repo.create(data)
        return content

    @handle_conflicts(entity="FileContent")
    @transactional
    async def create_batch(
        self, data: Sequence[FileContentModel]
    ) -> Sequence[FileContentModel]:
        """Register an app-bounded prepared set through one native bulk path.

        Args:
            data: Trusted content records; the caller bounds the set.
        Returns:
            Created records in unspecified native order, or none for empty
            input. The batch commits atomically or joins its caller's commit.
        Raises:
            ConflictException: A duplicate hash or identity rejects the batch.
        """
        contents = await self.repo.bulk_create(data)
        return contents

    async def get_by_id(self, id: int) -> FileContentModel:
        """Read required content metadata without loading references or bytes.

        Args:
            id: Internal content identity.
        Returns:
            The stored record with its original location.
        Raises:
            NotFoundException: The content does not exist.
        """
        content = await self.repo.get_by_id(id)
        content = self._check_for_id_existence(id, content)
        return content

    async def find_by_id(self, id: int) -> FileContentModel | None:
        """Read optional content metadata.

        Args:
            id: Internal content identity.
        Returns:
            The stored record, or None when absent.
        """
        content = await self.repo.get_by_id(id)
        return content

    async def find_by_sha256(self, sha256: str) -> FileContentModel | None:
        """Find an exact digest across all original destinations.

        Args:
            sha256: Trusted digest, passed unchanged.
        Returns:
            The stored content, or None; no bytes or records are created.
        """
        content = await self.repo.find_by_sha256(sha256)
        return content

    async def exists_by_sha256(self, sha256: str) -> bool:
        """Check registration through the focused native EXISTS selection.

        Args:
            sha256: Exact staged digest, without normalization.
        Returns:
            Whether content is registered anywhere; no metadata is loaded.
        """
        exists = await self.repo.exists_by_sha256(sha256)
        return exists

    async def get_by_ids(
        self, ids: Sequence[int]
    ) -> Sequence[FileContentModel]:
        """Read a bounded identity set in one native selection.

        Args:
            ids: Caller-bounded internal content IDs.
        Returns:
            Found records once each in unspecified order, omitting misses.
        """
        contents = await self.repo.get_by_ids(ids)
        return contents

    async def find_by_fingerprint(
        self, fingerprint: str
    ) -> FileContentModel | None:
        """Find an exact fingerprint across all original destinations.

        Args:
            fingerprint: Trusted fingerprint, passed unchanged.
        Returns:
            The stored content, or None; no bytes or records are created.
        """
        content = await self.repo.find_by_fingerprint(fingerprint)
        return content

    async def exists_by_fingerprint(self, fingerprint: str) -> bool:
        """Check registration through the focused native EXISTS selection.

        Args:
            fingerprint: Exact staged fingerprint, without normalization.
        Returns:
            Whether content is registered anywhere; no metadata is loaded.
        """
        exists = await self.repo.exists_by_fingerprint(fingerprint)
        return exists

    async def get_by_sha256s(
        self, hashes: Sequence[str]
    ) -> Sequence[FileContentModel]:
        """Read exact digest matches across destinations in one selection.

        Args:
            hashes: Caller-bounded exact lookup values.
        Returns:
            Found content in ascending ID order, omitting misses and repeats.
        """
        contents = await self.repo.get_by_sha256s(hashes)
        return contents

    async def exists_by_provider_id(self, provider_id: int) -> bool:
        """Check whether any content references the connection.

        Args:
            provider_id: Internal connection ID, active or inactive.
        Returns:
            Whether a reference exists, without fetching content records.
        """
        referenced = await self.repo.exists_by_provider_id(provider_id)
        return referenced

    async def get_referenced_provider_ids(
        self, provider_ids: Sequence[int]
    ) -> Sequence[int]:
        """Read only referenced IDs from a caller-bounded set.

        Args:
            provider_ids: Trusted candidate IDs; empty input is allowed.
        Returns:
            Used IDs once each in ascending order; empty input performs no I/O.
        """
        referenced = await self.repo.get_referenced_provider_ids(provider_ids)
        return referenced

    async def list(
        self,
        *,
        page: int = 1,
        per_page: int = 20,
        backend: StorageBackend | None = None,
        provider_id: int | None = None,
    ) -> PagedType[FileContentModel]:
        """List metadata with application-owned pagination conversion.

        Args:
            page: Trusted positive page number.
            per_page: Caller-bounded page size.
            backend: Optional exact backend filter.
            provider_id: Optional exact provider filter.
        Returns:
            ID-ordered content and its filtered total, even on empty pages.
        """
        result = await self.repo.list(
            limit=per_page,
            offset=(page - 1) * per_page,
            backend=backend,
            provider_id=provider_id,
        )
        return result
