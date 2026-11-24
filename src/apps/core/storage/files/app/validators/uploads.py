"""Publication checks using already-read upload facts."""

from papilio.errors.exceptions import ConflictException

from src.apps.core.storage.files.domain.models.contents import FileContentModel


class FileUploadValidation:
    @staticmethod
    def published_content(
        fingerprint: str, content: FileContentModel | None
    ) -> FileContentModel:
        """Require new publication when no committed content was found.

        Args:
            fingerprint: Staged fingerprint for an unresolved collision.
            content: New physical metadata, or None without publication.
        Returns:
            Trusted new metadata, without examining or adopting existing bytes.
        Raises:
            ConflictException: No current content or new publication exists.
        """
        if content is None:
            raise ConflictException(
                message="Stored path has no registered content",
                message_code="unregistered_file_content",
                unique_dict={"fingerprint": fingerprint},
            )
        return content
