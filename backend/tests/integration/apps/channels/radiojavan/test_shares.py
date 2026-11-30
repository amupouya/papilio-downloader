from collections.abc import Mapping
from json import dumps
from urllib.parse import parse_qs, urlsplit

import pytest

from src.apps.channels.radiojavan.shares.domain.models.targets import ShareKind
from src.apps.channels.radiojavan.shares.infra.http.links import (
    RadioJavanShareLinks,
)
from src.shared.infra.http.catalogues import CatalogueHTTP
from src.shared.media.errors import MediaSourceError

pytestmark = pytest.mark.integration


@pytest.mark.parametrize(
    ("variant", "payload", "expected"),
    [
        ("m", {"type": "mp3", "id": 12}, ("song", "12")),
        (
            "v",
            {"type": "video", "id": 19, "permlink": "Title-(Remix)"},
            ("video", "19"),
        ),
        ("p", {"type": "podcast", "id": 21}, ("podcast", "21")),
        (
            "v",
            {"type": "playlist", "subtype": "video", "id": "items12"},
            ("video_playlist", "items12"),
        ),
        ("p", {}, None),
        ("p", {"type": "podcast", "id": "https://other.example/file"}, None),
        ("m", {"type": "artist", "id": 12}, None),
    ],
)
async def test_short_link_uses_radiojavan_public_deeplink(
    variant: ShareKind,
    payload: dict[str, object],
    expected: tuple[str, str] | None,
) -> None:
    class ProviderReply(CatalogueHTTP):
        async def read(
            self,
            url: str,
            *,
            headers: Mapping[str, str] | None = None,
            max_bytes: int = 4 * 1024 * 1024,
        ) -> bytes:
            target = urlsplit(url)
            assert target.hostname == "www.radiojavan.com"
            assert target.path == "/api2/deeplink"
            assert parse_qs(target.query) == {
                "url": [f"https://rj.app/{variant}/abc"]
            }
            assert headers is None
            assert max_bytes == 64 * 1024
            return dumps(payload).encode()

    service = RadioJavanShareLinks(ProviderReply.__new__(ProviderReply))
    if expected is None:
        with pytest.raises(MediaSourceError):
            await service.resolve("abc", variant=variant)
    else:
        result = await service.resolve("abc", variant=variant)
        assert (result.kind, result.identity) == expected
