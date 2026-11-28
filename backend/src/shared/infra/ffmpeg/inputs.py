from pathlib import Path, PurePosixPath

from src.shared.media.errors import MediaSourceError


class MediaInputs:
    _demuxers = {
        "mp4": "mov",
        "m4a": "mov",
        "mov": "mov",
        "m4v": "mov",
        "webm": "matroska",
        "mkv": "matroska",
        "mka": "matroska",
        "ogg": "ogg",
        "opus": "ogg",
        "oga": "ogg",
        "mp3": "mp3",
        "aac": "aac",
        "wav": "wav",
        "flac": "flac",
        "ts": "mpegts",
        "mpeg": "mpeg",
        "mpg": "mpeg",
        "avi": "avi",
    }

    @classmethod
    def arguments(cls, path: Path, filename: str) -> list[str]:
        """Open a fixed local container with references disabled."""
        ext = PurePosixPath(filename).suffix.lower().lstrip(".")
        demuxer = cls._demuxers.get(ext)
        if demuxer is None:
            raise MediaSourceError("download_format_unsupported_container")
        options = ["-protocol_whitelist", "file", "-f", demuxer]
        if demuxer == "mov":
            options.extend(("-enable_drefs", "0"))
        return [*options, "-i", str(path)]
