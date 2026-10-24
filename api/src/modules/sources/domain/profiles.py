"""Conservative URL hints, never a claim about upstream stream availability."""

from urllib.parse import unquote, urlsplit

from downloader_contracts.quality import DownloadProfile, MediaOptions
from src.modules.sources.domain.platforms import source_platform
from src.modules.sources.domain.urls import validate_url


def media_options(url: str) -> MediaOptions:
    validate_url(url)
    platform = source_platform(url)
    path = unquote(urlsplit(url).path).lower().rstrip("/")
    suffix = path.rsplit("/", 1)[-1].rsplit(".", 1)[-1]
    audio = platform in {"spotify", "soundcloud"} or suffix in {
        "mp3",
        "m4a",
        "aac",
        "flac",
        "wav",
        "ogg",
        "opus",
        "aiff",
        "aif",
    }
    if platform == "radiojavan":
        audio = (
            any(
                part in {"mp3", "mp3s", "song", "podcast", "playlist"}
                for part in path.split("/")
            )
            and "video" not in path
        )
    if audio:
        return MediaOptions(
            kind="audio",
            profiles=[
                DownloadProfile.AUTO,
                DownloadProfile.AUDIO_128,
                DownloadProfile.AUDIO_192,
                DownloadProfile.AUDIO_320,
            ],
            recommended=DownloadProfile.AUDIO_192,
        )
    if suffix in {"jpg", "jpeg", "png", "webp", "heic", "avif"}:
        return MediaOptions(
            kind="image",
            profiles=[DownloadProfile.AUTO],
            recommended=DownloadProfile.AUTO,
        )
    known_video = (
        platform == "youtube"
        or suffix
        in {
            "mp4",
            "mkv",
            "webm",
            "mov",
            "avi",
            "mpeg",
            "m4v",
        }
        or (platform == "radiojavan" and "video" in path.split("/"))
    )
    return MediaOptions(
        kind="video" if known_video else "unknown",
        profiles=list(DownloadProfile),
        recommended=DownloadProfile.AUTO,
    )
