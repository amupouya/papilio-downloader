from src.shared.infra.ytdlp.schemas import ExtractionRequest

SOUNDCLOUD_HOSTS = (
    "soundcloud.com",
    "sndcdn.com",
    "playback.media-streaming.soundcloud.cloud",
)


def soundcloud_request(url: str, *, extractor: str) -> ExtractionRequest:
    return ExtractionRequest(
        url=url,
        extractor=extractor,
        hosts=SOUNDCLOUD_HOSTS,
        format=(
            "bestaudio[format_id!*=preview][protocol^=http][url^=https]/"
            "bestaudio[format_id!*=preview][protocol^=m3u8]"
        ),
        max_entries=100,
    )
