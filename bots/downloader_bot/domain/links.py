"""Telegram text boundary; network validation belongs to the backend."""

import re
from collections.abc import Sequence
from urllib.parse import urlsplit

_LINK = re.compile(
    r"(?<![\w@./-])(?:https?://[^\s<>]+|"
    r"(?:[^\W_](?:[\w-]*[^\W_])?\.)+"
    r"(?:xn--[a-z0-9-]+|[^\W\d_]{2,63})"
    r"(?::[0-9]+)?(?:[/?#][^\s<>]*)?)",
    re.IGNORECASE,
)


def message_links(text: str, entities: Sequence[str] = ()) -> list[str]:
    candidates = list(entities) if entities else _LINK.findall(text)
    links = []
    for candidate in candidates:
        if not entities and text.strip() != candidate:
            for opener, closer in (("(", ")"), ("[", "]"), ("{", "}")):
                while candidate.endswith(closer) and candidate.count(
                    closer
                ) > candidate.count(opener):
                    candidate = candidate[:-1]
        try:
            if not urlsplit(candidate).scheme or re.fullmatch(
                r"[^\s/:]+:[0-9]+(?:[/?#].*)?", candidate
            ):
                candidate = "https://" + candidate
            if urlsplit(candidate).scheme.lower() not in {"http", "https"}:
                continue
        except ValueError:
            # Preserve malformed HTTP input for the backend's typed rejection.
            if not candidate.lower().startswith(("http://", "https://")):
                continue
        # Repeated occurrences still count as multiple supplied links.
        links.append(candidate)
    return links


def playlist_links(text: str) -> list[str]:
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    if not 1 <= len(lines) <= 50:
        raise ValueError("playlist_links_required")
    parsed = [message_links(line) for line in lines]
    if any(len(urls) != 1 or len(urls[0]) > 2048 for urls in parsed):
        raise ValueError("playlist_links_required")
    return [urls[0] for urls in parsed]
