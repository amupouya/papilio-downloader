"""Private application URLs for logical file references."""

import re

FILE_ROUTE = "/admin/storage/files"


class FileURLs:
    _content = re.compile(rf"{FILE_ROUTE}/([1-9][0-9]{{0,18}})/content")

    @staticmethod
    def build(file_id: int) -> str:
        return f"{FILE_ROUTE}/{file_id}/content"

    @staticmethod
    def parse(url: str) -> int | None:
        match = FileURLs._content.fullmatch(url)
        if match is None:
            result = None
        else:
            value = int(match[1])
            result = value if value <= 2**63 - 1 else None
        return result
