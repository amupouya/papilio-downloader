from mimetypes import guess_file_type
from re import compile

from src.apps.core.storage.files.domain.dtos.uploads import FileUpload
from src.shared.enums.media import MediaKind
from src.shared.media.results import MediaAsset


class DownloadUploadMapper:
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
    def upload(cls, asset: MediaAsset) -> FileUpload:
        """Map provider metadata to a safe logical file name and MIME type."""
        title = cls._unsafe.sub(" ", asset.title or "").strip(" .")[:192]
        extension = asset.extension.lower()
        name = title or asset.kind.value
        if cls._extension.fullmatch(extension):
            suffix = "." + extension
            if not name.lower().endswith(suffix):
                name += suffix
        mime, _ = guess_file_type(name)
        mime = cls._mime.get((asset.kind, extension), mime)
        if mime is None or not mime.startswith(cls._prefix[asset.kind]):
            mime = "application/octet-stream"
        return FileUpload(original_name=name, mime_type=mime)
