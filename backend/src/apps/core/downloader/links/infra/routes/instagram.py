from base64 import b64decode

from src.apps.core.downloader.links.domain.enums.operations import (
    LinkOperation as Op,
)
from src.apps.core.downloader.links.domain.errors import LinkError
from src.apps.core.downloader.links.domain.models.addresses import LinkAddress
from src.apps.core.downloader.links.domain.models.events import LinkTarget
from src.apps.core.downloader.links.infra.routes.identities import (
    LinkIdentity,
)
from src.shared.enums.channels import DownloadChannel


class InstagramLinkParser:
    hosts = ("instagram.com", "m.instagram.com")

    _CODE = r"[A-Za-z0-9_-]{3,48}"
    _NUMBER = r"[0-9]{1,24}"
    _MEDIA_PATHS = frozenset({"p", "tv", "reel", "reels"})

    @classmethod
    def _media_path(cls, parts: tuple[str, ...]) -> tuple[str, ...]:
        match parts:
            case [*prefix, "embed", "captioned"] | [*prefix, "embed"] if (
                len(prefix) in {2, 3} and prefix[-2] in cls._MEDIA_PATHS
            ):
                parts = tuple(prefix)
        return parts

    @classmethod
    def _highlight_id(cls, token: str) -> str:
        LinkIdentity.require(token, r"[A-Za-z0-9_-]{10,70}={0,2}")
        try:
            decoded = b64decode(
                token + "=" * (-len(token) % 4), altchars=b"-_", validate=True
            ).decode("ascii")
        except (ValueError, UnicodeError):
            raise LinkError("invalid_source_identity") from None
        prefix, _, value = decoded.partition(":")
        if prefix != "highlight":
            raise LinkError("unsupported_instagram_link")
        return LinkIdentity.require(value, cls._NUMBER)

    @classmethod
    def _member(cls, address: LinkAddress) -> str | None:
        member = LinkIdentity.parameter(address, "story_media_id")
        return (
            LinkIdentity.require(member, cls._NUMBER)
            if member is not None
            else None
        )

    @classmethod
    def parse(cls, address: LinkAddress) -> LinkTarget:
        channel = DownloadChannel.INSTAGRAM
        member = None
        match cls._media_path(address.parts):
            case ["share", ("p" | "tv"), code]:
                operation, target = (
                    Op.SHARED_POST,
                    LinkIdentity.require(code, cls._CODE),
                )
            case ["share", ("reel" | "reels"), code]:
                operation, target = (
                    Op.SHARED_REEL,
                    LinkIdentity.require(code, cls._CODE),
                )
            case [("p" | "tv"), code] | [_, ("p" | "tv"), code]:
                operation, target = (
                    Op.POST,
                    LinkIdentity.require(code, cls._CODE),
                )
            case [("reel" | "reels"), code] | [_, ("reel" | "reels"), code]:
                if code == "audio":
                    raise LinkError("unsupported_instagram_link")
                operation, target = (
                    Op.REEL,
                    LinkIdentity.require(code, cls._CODE),
                )
            case ["share", code]:
                operation, target = (
                    Op.REDIRECT,
                    LinkIdentity.require(code, cls._CODE),
                )
            case ["stories", "highlights", highlight, *tail] if len(tail) <= 1:
                operation, target = (
                    Op.HIGHLIGHT,
                    LinkIdentity.require(highlight, cls._NUMBER),
                )
                member = (
                    LinkIdentity.require(tail[0], cls._NUMBER)
                    if tail
                    else cls._member(address)
                )
            case ["stories", username, *tail] if len(tail) <= 1:
                if username.lower() in {"highlights", "me"}:
                    raise LinkError("unsupported_instagram_link")
                operation = Op.STORY
                target = LinkIdentity.require(username, r"[A-Za-z0-9_.]{1,30}")
                member = (
                    LinkIdentity.require(tail[0], cls._NUMBER)
                    if tail
                    else cls._member(address)
                )
            case ["s", token]:
                operation, target = Op.HIGHLIGHT, cls._highlight_id(token)
                member = cls._member(address)
            case _:
                raise LinkError("unsupported_instagram_link")
        return LinkTarget(
            channel, operation, address.url, target, member_id=member
        )
