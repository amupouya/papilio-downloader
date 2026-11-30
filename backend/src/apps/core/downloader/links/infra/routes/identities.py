import re

from src.apps.core.downloader.links.domain.errors import LinkError
from src.apps.core.downloader.links.domain.models.addresses import LinkAddress


class LinkIdentity:
    @staticmethod
    def require(value: str | None, pattern: str) -> str:
        if value is None or not re.fullmatch(pattern, value):
            raise LinkError("invalid_source_identity")
        return value

    @staticmethod
    def search_query(value: str | None) -> str:
        if value is None:
            raise LinkError("invalid_search_query")
        query = value.strip()
        if not query or len(query) > 200:
            raise LinkError("invalid_search_query")
        return query

    @staticmethod
    def parameter(address: LinkAddress, name: str) -> str | None:
        """Read a query parameter only when it occurs exactly once."""
        values = [value for key, value in address.query if name == key]
        return values[0] if len(values) == 1 else None
