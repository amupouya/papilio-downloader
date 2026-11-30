from enum import StrEnum


class SearchSource(StrEnum):
    YOUTUBE = "youtube"
    SOUNDCLOUD = "soundcloud"
    PINTEREST = "pinterest"


class SearchFailure(StrEnum):
    DISABLED = "search_disabled"
    UNAVAILABLE = "search_provider_unavailable"
