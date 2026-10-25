from dataclasses import dataclass


def input_container(prefix: bytes) -> str | None:
    if prefix[4:8] == b"ftyp":
        return "mov"
    if prefix.startswith(b"\x1aE\xdf\xa3"):
        return "matroska"
    if prefix.startswith(b"OggS"):
        return "ogg"
    if prefix.startswith(b"fLaC"):
        return "flac"
    if prefix.startswith(b"FLV"):
        return "flv"
    if prefix.startswith(b"\x30\x26\xb2\x75\x8e\x66\xcf\x11"):
        return "asf"
    if prefix.startswith(b"\x00\x00\x01\xba"):
        return "mpeg"
    if prefix.startswith(b"FORM") and prefix[8:12] in {b"AIFF", b"AIFC"}:
        return "aiff"
    if prefix.startswith(b"caff"):
        return "caf"
    if prefix.startswith((b"#AMR\n", b"#AMR-WB\n")):
        return "amr"
    if prefix.startswith(b"RIFF"):
        return {b"WAVE": "wav", b"AVI ": "avi"}.get(prefix[8:12])
    if prefix.startswith(b"ID3"):
        return "mp3"
    if len(prefix) >= 2 and prefix[0] == 255:
        if prefix[1] & 0xF6 == 0xF0:
            return "aac"
        if prefix[1] & 0xE0 == 0xE0:
            return "mp3"
    return None


@dataclass(frozen=True)
class OutputPlan:
    extension: str
    video_codec: str | None
    audio_codec: str


def output_plan(
    video_codec: str | None, audio_codec: str | None
) -> OutputPlan:
    if video_codec is not None:
        return OutputPlan(
            ".mp4",
            "copy" if video_codec == "h264" else "libx264",
            "copy" if audio_codec == "aac" else "aac",
        )
    if audio_codec is not None:
        return OutputPlan(
            ".mp3", None, "copy" if audio_codec == "mp3" else "libmp3lame"
        )
    raise ValueError("incomplete_file")


def requires_extraction(url: str, content_type: str, encoding: str) -> bool:
    """Pages and stream manifests describe media; they are not final files."""
    from urllib.parse import urlsplit

    return (
        content_type.lower()
        in {
            "text/html",
            "application/xhtml+xml",
            "application/json",
            "application/vnd.apple.mpegurl",
            "application/x-mpegurl",
            "audio/mpegurl",
            "audio/x-mpegurl",
            "application/dash+xml",
        }
        or encoding != "identity"
        or urlsplit(url).path.lower().endswith((".m3u8", ".mpd"))
    )
