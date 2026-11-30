from html.parser import HTMLParser
from json import loads


class ThreadsPostDocument(HTMLParser):
    def __init__(self, code: str) -> None:
        super().__init__()
        self.code = code
        self.post: dict[str, object] | None = None
        self.in_payload = False

    def handle_starttag(
        self, tag: str, attrs: list[tuple[str, str | None]]
    ) -> None:
        if tag == "script":
            fields = dict(attrs)
            self.in_payload = (
                fields.get("type") == "application/json"
                and "data-sjs" in fields
            )

    def handle_endtag(self, tag: str) -> None:
        if tag == "script":
            self.in_payload = False

    def handle_data(self, data: str) -> None:
        if self.in_payload and self.post is None:
            try:
                pending: list[object] = [loads(data)]
            except (ValueError, RecursionError):
                pending = []
            while pending:
                node = pending.pop()
                if isinstance(node, dict):
                    if node.get("code") == self.code and "media_type" in node:
                        self.post = node
                        break
                    pending.extend(node.values())
                elif isinstance(node, list):
                    pending.extend(node)
