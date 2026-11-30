from urllib.parse import parse_qs, urlsplit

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


class YouTubeLinkParser:
    hosts = (
        "youtube.com",
        "m.youtube.com",
        "music.youtube.com",
        "youtu.be",
        "youtube-nocookie.com",
        "gaming.youtube.com",
    )

    _ID = r"[A-Za-z0-9_-]{11}"
    _LIST = r"[A-Za-z0-9_-]{2,128}"

    @classmethod
    def parse(cls, address: LinkAddress) -> LinkTarget:
        channel = DownloadChannel.YOUTUBE
        playlist = LinkIdentity.parameter(address, "list")
        seed = None
        match address.host, address.parts:
            case "youtu.be", [code] if playlist is not None:
                seed = LinkIdentity.require(code, cls._ID)
                key, operation = (
                    LinkIdentity.require(playlist, cls._LIST),
                    Op.PLAYLIST,
                )
            case "youtu.be", [code]:
                key, operation = LinkIdentity.require(code, cls._ID), Op.VIDEO
            case "youtu.be", _:
                raise LinkError("unsupported_youtube_link")
            case _, (
                ["playlist" | "view_play_list"]
                | ["embed", "videoseries"]
                | ["embed"]
            ):
                key, operation = (
                    LinkIdentity.require(playlist, cls._LIST),
                    Op.PLAYLIST,
                )
            case _, ["watch"] if playlist is not None:
                key, operation = (
                    LinkIdentity.require(playlist, cls._LIST),
                    Op.PLAYLIST,
                )
                if video := LinkIdentity.parameter(address, "v"):
                    seed = LinkIdentity.require(video, cls._ID)
            case "music.youtube.com", ["browse", code] if code.startswith(
                ("VL", "MPRE")
            ):
                identity = code[2:] if code.startswith("VL") else code
                key = LinkIdentity.require(identity, cls._LIST)
                operation = Op.PLAYLIST
            case _, ["watch"]:
                key = LinkIdentity.require(
                    LinkIdentity.parameter(address, "v"), cls._ID
                )
                operation = Op.VIDEO
            case _, ["attribution_link"]:
                try:
                    nested = urlsplit(
                        LinkIdentity.parameter(address, "u") or ""
                    )
                except ValueError:
                    raise LinkError("unsupported_youtube_link") from None
                if nested.scheme or nested.netloc or nested.path != "/watch":
                    raise LinkError("unsupported_youtube_link")
                values = parse_qs(nested.query)
                videos = values.get("v", [])
                playlists = values.get("list", [])
                video = videos[0] if len(videos) == 1 else None
                if playlists:
                    key = LinkIdentity.require(
                        playlists[0] if len(playlists) == 1 else None,
                        cls._LIST,
                    )
                    operation = Op.PLAYLIST
                    if video is not None:
                        seed = LinkIdentity.require(video, cls._ID)
                else:
                    key, operation = (
                        LinkIdentity.require(video, cls._ID),
                        Op.VIDEO,
                    )
            case _, [("embed" | "v" | "live" | "shorts"), code] if (
                playlist is not None
            ):
                seed = LinkIdentity.require(code, cls._ID)
                key, operation = (
                    LinkIdentity.require(playlist, cls._LIST),
                    Op.PLAYLIST,
                )
            case _, ["shorts", code]:
                key, operation = LinkIdentity.require(code, cls._ID), Op.SHORTS
            case _, [("embed" | "v" | "live"), code]:
                key, operation = LinkIdentity.require(code, cls._ID), Op.VIDEO
            case _, ["results"]:
                key = LinkIdentity.search_query(
                    LinkIdentity.parameter(address, "search_query")
                )
                operation = Op.SEARCH
            case _:
                raise LinkError("unsupported_youtube_link")
        return LinkTarget(channel, operation, address.url, key, member_id=seed)
