from dataclasses import dataclass
from mimetypes import guess_file_type
from re import compile

from src.shared.enums.media import MediaKind
from src.shared.media.results import MediaAsset


@dataclass(frozen=True, slots=True)
class MediaFile:
    name: str
    mime_type: str
    resolution: int | None = None


class MediaDescriptors:
    _unsafe = compile(r"[\x00-\x1f\x7f/\\]+")
    _extension = compile(r"[a-z0-9]{1,12}")
    _mime = {
        (MediaKind.VIDEO, "ts"): "video/mp2t",
        (MediaKind.AUDIO, "mp4"): "audio/mp4",
        (MediaKind.AUDIO, "webm"): "audio/webm",
    }
    _prefix = {
        MediaKind.PHOTO: "image/",
        MediaKind.AUDIO: "audio/",
        MediaKind.VIDEO: "video/",
    }

    @classmethod
    def describe(
        cls, asset: MediaAsset, *, media_type: str | None = None
    ) -> MediaFile:
        """Map provider metadata to a safe logical file name and MIME type."""
        title = cls._unsafe.sub(" ", asset.title or "").strip(" .")[:192]
        extension = asset.extension.lower()
        kind = asset.kind
        if asset.manifest and kind is MediaKind.VIDEO:
            if media_type == "audio/mp4":
                kind, extension = MediaKind.AUDIO, "m4a"
            elif media_type == "audio/webm":
                kind, extension = MediaKind.AUDIO, "webm"
        name = title or kind.value
        if cls._extension.fullmatch(extension):
            suffix = "." + extension
            if not name.lower().endswith(suffix):
                name += suffix
        mime, _ = guess_file_type(name)
        mime = cls._mime.get((kind, extension), mime)
        if mime is None or not mime.startswith(cls._prefix[kind]):
            mime = "application/octet-stream"
        width, height = asset.metadata.width, asset.metadata.height
        resolution = min(width, height) if width and height else None
        return MediaFile(name, mime, resolution)

    @classmethod
    def kind_for(cls, filename: str, mime_type: str) -> MediaKind | None:
        """Use the MIME type or file extension to identify media."""
        mime, _ = (
            guess_file_type(filename)
            if mime_type == "application/octet-stream"
            else (mime_type, None)
        )
        result = next(
            (
                kind
                for kind, prefix in cls._prefix.items()
                if mime and mime.startswith(prefix)
            ),
            None,
        )
        return result
