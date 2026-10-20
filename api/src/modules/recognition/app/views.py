from dataclasses import asdict

from downloader_contracts.music import RecognitionView
from src.modules.recognition.domain.records import RecognitionRecord


def recognition_view(value: RecognitionRecord) -> RecognitionView:
    return RecognitionView.model_validate(
        {
            **asdict(value),
            "operation": "sources"
            if value.input_kind == "sources"
            else "recognize",
        }
    )
