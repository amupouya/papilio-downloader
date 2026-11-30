from dataclasses import dataclass

from src.shared.media.results import MediaBody


@dataclass(frozen=True, slots=True)
class FormattedMedia:
    filename: str
    mime_type: str
    body: MediaBody
