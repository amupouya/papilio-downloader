from html.parser import HTMLParser

_MAX_MEDIA_REFERENCES = 128

_MEDIA_TAGS = {"video", "audio"}
_OPEN_GRAPH_MEDIA = {
    "og:video",
    "og:video:url",
    "og:video:secure_url",
    "og:audio",
    "og:audio:url",
    "og:audio:secure_url",
}


class MediaMarkup(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.base: str | None = None
        self.sources: list[tuple[str, str | None]] = []
        self._media_depth = 0
        self.exceeds_limit = False

    def handle_starttag(
        self, tag: str, attrs: list[tuple[str, str | None]]
    ) -> None:
        values = dict(attrs)
        if tag == "base" and self.base is None:
            self.base = values.get("href")
        if tag in _MEDIA_TAGS:
            self._media_depth += 1
            self._record(values.get("src"), values.get("type"))
        elif tag == "source" and self._media_depth:
            self._record(values.get("src"), values.get("type"))
        elif tag == "meta" and values.get("property") in _OPEN_GRAPH_MEDIA:
            self._record(values.get("content"), None)

    def handle_endtag(self, tag: str) -> None:
        if tag in _MEDIA_TAGS and self._media_depth:
            self._media_depth -= 1

    def _record(self, url: str | None, media_type: str | None) -> None:
        if not url:
            return
        if len(self.sources) == _MAX_MEDIA_REFERENCES:
            self.exceeds_limit = True
        else:
            self.sources.append((url, media_type))
