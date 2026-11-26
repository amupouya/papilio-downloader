from enum import StrEnum


class HTTPFailure(StrEnum):
    INVALID_URL = "invalid_url"
    UNSAFE_DESTINATION = "unsafe_destination"
    INVALID_REDIRECT = "invalid_redirect"
    HTTP_ERROR = "http_error"
    TRANSFER_FAILED = "transfer_failed"
    UNSUPPORTED_ENCODING = "unsupported_encoding"
    FILE_TOO_LARGE = "file_too_large"
    EMPTY_FILE = "empty_file"


class PublicHTTPError(Exception):
    def __init__(
        self, code: HTTPFailure, *, status: int | None = None
    ) -> None:
        super().__init__(code.value)
        self.code = code
        self.status = status
