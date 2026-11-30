from dataclasses import dataclass

from src.apps.core.media.formats.domain.enums.format import OutputFormat
from src.apps.core.media.inspection.app.helper.tracks import MediaTracks
from src.apps.core.media.inspection.domain.models.inspection import (
    MediaInspection,
)
from src.shared.media.errors import MediaSourceError


@dataclass(frozen=True, slots=True)
class Encoding:
    extension: str
    mime: str
    arguments: tuple[str, ...]
    verify_audio: bool = False


class FormatCommands:
    _copy_audio = {
        "aac": ("m4a", "audio/mp4", "mp4"),
        "mp3": ("mp3", "audio/mpeg", "mp3"),
        "opus": ("opus", "audio/ogg", "ogg"),
        "vorbis": ("ogg", "audio/ogg", "ogg"),
        "flac": ("flac", "audio/flac", "flac"),
    }
    _fragmented = ("-movflags", "+frag_keyframe+empty_moov+default_base_moof")

    @classmethod
    def select(
        cls, media: MediaInspection, output: OutputFormat
    ) -> Encoding | None:
        """Encode only for an explicitly requested change."""
        if output.audio_only:
            result = cls._audio(media, output)
        elif (height := output.height) is not None:
            result = cls._video(media, height)
        else:
            result = None
        return result

    @classmethod
    def _audio(
        cls, media: MediaInspection, output: OutputFormat
    ) -> Encoding | None:
        track = MediaTracks.audio(media)
        if track is None:
            raise MediaSourceError("download_audio_unavailable")
        bitrate = output.bitrate
        if bitrate is None:
            audio = cls._copy_audio.get(
                track.codec or "", ("mka", "audio/x-matroska", "matroska")
            )
            encoding = (
                cls._audio_command(*audio, ("-c:a", "copy"))
                if MediaTracks.video(media)
                else None
            )
        elif (
            track.codec == "mp3"
            and track.bit_rate is not None
            and track.bit_rate <= bitrate * 1000
            and MediaTracks.video(media) is None
        ):
            encoding = None
        else:
            encoding = cls._audio_command(
                "mp3",
                "audio/mpeg",
                "mp3",
                ("-c:a", "libmp3lame", "-b:a", f"{bitrate}k"),
            )
        return encoding

    @classmethod
    def _audio_command(
        cls, extension: str, mime: str, muxer: str, codec: tuple[str, ...]
    ) -> Encoding:
        args = ("-map", "0:a:0", *codec, "-f", muxer)
        if muxer == "mp4":
            args += cls._fragmented
        return Encoding(extension, mime, args, verify_audio=True)

    @classmethod
    def _video(cls, media: MediaInspection, height: int) -> Encoding | None:
        track = MediaTracks.video(media)
        if track is None or track.height is None or track.width is None:
            raise MediaSourceError("download_video_unavailable")
        encoding = None
        if min(track.width, track.height) > height:
            scale = (
                f"scale='if(gte(iw,ih),-2,{height})':"
                f"'if(gte(iw,ih),{height},-2)':flags=lanczos"
            )
            audio = MediaTracks.audio(media)
            mp4 = audio is None or audio.codec in {
                "aac",
                "mp3",
                "alac",
            }
            extension, mime, muxer = (
                ("mp4", "video/mp4", "mp4")
                if mp4
                else ("mkv", "video/x-matroska", "matroska")
            )
            args = (
                "-map",
                "0:V:0",
                "-map",
                "0:a:0?",
                "-vf",
                scale,
                "-c:v",
                "libx264",
                "-crf",
                "18",
                "-preset",
                "veryfast",
                "-c:a",
                "copy",
                "-f",
                muxer,
            )
            if mp4:
                args += cls._fragmented
            encoding = Encoding(extension, mime, args)
        return encoding
