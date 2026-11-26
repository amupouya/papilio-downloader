"""Private application URLs for logical file references."""

import re

FILE_ROUTE = "/admin/storage/files"


def file_url(file_id: int) -> str:
    return f"{FILE_ROUTE}/{file_id}/content"


def file_id_from_url(url: str) -> int | None:
    match = re.fullmatch(rf"{FILE_ROUTE}/([1-9][0-9]{{0,18}})/content", url)
    if match is None:
        result = None
    else:
        value = int(match[1])
        result = value if value <= 2**63 - 1 else None
    return result
