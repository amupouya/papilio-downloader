from enum import StrEnum


class SearchFailure(StrEnum):
    INVALID_RESPONSE = "invalid_search_response"
    REPEATED_CURSOR = "repeated_search_cursor"
    UNAVAILABLE = "search_provider_unavailable"
    TIMEOUT = "search_timeout"
