from dataclasses import dataclass
from typing import Literal

from downloader_contracts.messaging import Message
from downloader_contracts.music import MusicTrack

GROUP = "music.recognition.v1"
KIND = "music.recognition.requested.v1"


@dataclass(frozen=True)
class RecognitionRecord:
    id: str
    owner_id: int
    request_key: str
    input_value: str
    status: str = "queued"
    token: str | None = None
    track: MusicTrack | None = None
    error: str | None = None
    status_message_id: int | None = None
    matches: tuple[MusicTrack, ...] = ()
    input_kind: Literal["url", "upload", "sources"] = "url"
    input_digest: str | None = None


def recognition_message(value: RecognitionRecord) -> Message:
    return Message(value.id, GROUP, KIND, value.id)


class RecognitionRejected(ValueError):
    pass
