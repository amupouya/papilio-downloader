from enum import StrEnum


class OutputFormat(StrEnum):
    ORIGINAL = "original"
    AUDIO = "audio"
    VIDEO_360 = "v360"
    VIDEO_480 = "v480"
    VIDEO_720 = "v720"
    VIDEO_1080 = "v1080"
    MP3_128 = "a128"
    MP3_192 = "a192"
    MP3_320 = "a320"

    @classmethod
    def video(cls) -> tuple["OutputFormat", ...]:
        return cls.VIDEO_360, cls.VIDEO_480, cls.VIDEO_720, cls.VIDEO_1080

    @classmethod
    def mp3(cls) -> tuple["OutputFormat", ...]:
        return cls.MP3_128, cls.MP3_192, cls.MP3_320

    @property
    def height(self) -> int | None:
        return int(self.value[1:]) if self in self.video() else None

    @property
    def bitrate(self) -> int | None:
        return int(self.value[1:]) if self in self.mp3() else None

    @property
    def audio_only(self) -> bool:
        return self is self.AUDIO or self in self.mp3()
