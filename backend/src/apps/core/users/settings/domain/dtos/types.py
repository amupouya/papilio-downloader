"""Input types for this capability."""

from typing import Literal

from src.apps.core.media.formats.domain.enums.format import OutputFormat

type VideoFormat = Literal[
    OutputFormat.VIDEO_360,
    OutputFormat.VIDEO_480,
    OutputFormat.VIDEO_720,
    OutputFormat.VIDEO_1080,
]

type AudioFormat = Literal[
    OutputFormat.AUDIO,
    OutputFormat.MP3_128,
    OutputFormat.MP3_192,
    OutputFormat.MP3_320,
]
