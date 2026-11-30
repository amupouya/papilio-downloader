"""Validate byte ranges at the manifest boundary."""

from src.apps.core.media.streams.domain.models.manifests import ByteRange


class ManifestRanges:
    @staticmethod
    def create(start: int, length: int) -> ByteRange:
        if start < 0 or length <= 0 or start + length > 2**63:
            raise ValueError("invalid_byte_range")
        return ByteRange(start, length)
