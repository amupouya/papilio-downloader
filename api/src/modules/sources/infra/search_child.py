"""One upstream search page in an isolated public-network-only process.

Pinned extractor pagination is used directly: fetching the next page does not
repeat the preceding pages, resolve each result, or download media.
"""

import json
import logging
import math
import os
import re
import resource
import select
import sys
import time
from typing import Any, cast
from urllib.parse import urlencode, urlsplit

from downloader_contracts.search import (
    SearchCover,
    SearchMedia,
    SearchPlatform,
    SearchResult,
    SourceSearchPage,
    SourceSearchRequest,
)
from src.modules.sources.domain.urls import validate_url
from src.modules.sources.infra.network import install_public_network


class QuietLog:
    def debug(self, *args):
        pass

    warning = error = debug


def cover_url(info: dict) -> str | None:
    # Prefer a native medium-size image over multi-megabyte originals.
    medium = [
        row
        for row in info.get("thumbnails") or []
        if isinstance(row, dict)
        and isinstance(row.get("width"), (int, float))
        and 0 < row["width"] <= 736
    ]
    candidates = [
        row.get("url")
        for row in sorted(medium, key=lambda row: row["width"], reverse=True)
    ]
    candidates.append(info.get("thumbnail"))
    candidates.extend(
        row.get("url")
        for row in reversed(info.get("thumbnails") or [])
        if isinstance(row, dict)
    )
    for url in candidates:
        if not isinstance(url, str):
            continue
        try:
            return SearchCover(cover_url=url).cover_url
        except ValueError:
            continue
    return None


def result(info: dict, platform: SearchPlatform) -> SearchResult:
    url = validate_url(info.get("webpage_url") or info["url"])
    host = urlsplit(url).hostname
    expected = {
        SearchPlatform.YOUTUBE: {"www.youtube.com", "youtube.com"},
        SearchPlatform.SOUNDCLOUD: {"soundcloud.com", "www.soundcloud.com"},
    }[platform]
    if host not in expected:
        raise ValueError("invalid_search_result")
    return SearchResult(
        id=str(info["id"]),
        title=str(info.get("title") or "Untitled")[:500],
        webpage_url=url,
        creator=str(info.get("uploader") or info.get("channel") or "")[:200]
        or None,
        duration=info.get("duration"),
        views=info.get("view_count"),
        download_restricted=bool(info.get("download_restricted")),
        cover_url=(
            f"https://i.ytimg.com/vi/{info['id']}/hqdefault.jpg"
            if platform == SearchPlatform.YOUTUBE
            and re.fullmatch(r"[A-Za-z0-9_-]{11}", str(info["id"]))
            else cover_url(info)
        ),
    )


def youtube_response(extractor: Any, query: dict, config: dict, cursor: dict):
    return extractor._extract_response(
        item_id="search",
        ep="search",
        query=query,
        default_client="web",
        ytcfg=config,
        headers=extractor.generate_api_headers(
            ytcfg=config,
            visitor_data=cursor.get("visitor"),
            default_client="web",
        ),
        check_get_keys=("contents", "onResponseReceivedCommands"),
    )


def youtube(client: Any, request: SourceSearchRequest) -> SourceSearchPage:
    from yt_dlp.extractor.youtube import YoutubeSearchIE
    from yt_dlp.utils import ExtractorError, variadic
    from yt_dlp.utils.traversal import traverse_obj

    extractor = YoutubeSearchIE(client)
    cursor = request.continuation or {}
    config = cursor.get("config") or extractor._get_default_ytcfg("web")
    config = {
        key: value
        for key, value in config.items()
        if key
        in {
            "INNERTUBE_CONTEXT",
            "INNERTUBE_CONTEXT_CLIENT_NAME",
            "INNERTUBE_CLIENT_VERSION",
            "INNERTUBE_API_KEY",
            "VISITOR_DATA",
            "SESSION_INDEX",
            "LOGGED_IN",
        }
    }
    query = {"query": request.query, "params": extractor._SEARCH_PARAMS}
    query.update(cursor.get("continuation") or {})
    try:
        response = youtube_response(extractor, query, config, cursor)
    except ExtractorError:
        # Native anonymous defaults avoid a homepage request for each phrase.
        # If the upstream defaults have changed, retry with fresh web context,
        # retaining the same continuation under the outer process deadline.
        config = extractor._download_ytcfg("web", "search")
        response = youtube_response(extractor, query, config, cursor)
    if not isinstance(response, dict):
        raise ValueError("search_unavailable")
    # The pinned helper accepts tuple paths; its bundled stub omits them.
    contents = cast(Any, traverse_obj)(
        response,
        (
            "contents",
            "twoColumnSearchResultsRenderer",
            "primaryContents",
            "sectionListRenderer",
            "contents",
        ),
        (
            "onResponseReceivedCommands",
            0,
            "appendContinuationItemsAction",
            "continuationItems",
        ),
    )
    continuation = [None]
    entries = list(
        extractor._extract_entries(
            {"contents": list(variadic(contents))}, continuation
        )
    )
    rows = [
        result(row, request.platform)
        for row in entries
        if row.get("ie_key") == "Youtube"
    ]
    config = {
        key: value
        for key, value in config.items()
        if key
        in {
            "INNERTUBE_CONTEXT",
            "INNERTUBE_CONTEXT_CLIENT_NAME",
            "INNERTUBE_CLIENT_VERSION",
            "INNERTUBE_API_KEY",
            "VISITOR_DATA",
            "SESSION_INDEX",
            "LOGGED_IN",
        }
    }
    return SourceSearchPage(
        results=rows,
        continuation={
            "config": config,
            "continuation": continuation[0],
            "visitor": extractor._extract_visitor_data(response),
        }
        if continuation[0]
        else None,
    )


def soundcloud(client: Any, request: SourceSearchRequest) -> SourceSearchPage:
    from yt_dlp.extractor.soundcloud import SoundcloudSearchIE

    extractor = SoundcloudSearchIE(client)
    extractor.initialize()
    cursor = request.continuation or {}
    url = cursor.get("url") or (
        "https://api-v2.soundcloud.com/search/tracks?"
        + urlencode(
            {
                "q": request.query,
                "limit": 10,
                "linked_partitioning": 1,
                "offset": 0,
            }
        )
    )
    parsed = urlsplit(validate_url(url))
    if (
        parsed.hostname != "api-v2.soundcloud.com"
        or parsed.path != "/search/tracks"
    ):
        raise ValueError("invalid_search_cursor")
    response = extractor._call_api(
        url, "search", "Searching SoundCloud", headers=extractor._HEADERS
    )
    if not isinstance(response, dict):
        raise ValueError("search_unavailable")
    rows = [
        result(
            soundcloud_metadata(extractor, item),
            request.platform,
        )
        for item in response.get("collection") or []
        if item
    ]
    next_url = response.get("next_href")
    return SourceSearchPage(
        results=rows, continuation={"url": next_url} if next_url else None
    )


def soundcloud_metadata(extractor: Any, item: dict) -> dict:
    # Catalogue rendering must not invoke format/DRM/geo extraction. A blocked
    # track remains a labelled search hit instead of failing the entire page.
    user = item.get("user") or {}
    protocols = [
        str(row.get("format", {}).get("protocol", ""))
        for row in (item.get("media") or {}).get("transcodings", [])
    ]
    restricted = item.get("policy") in {"BLOCK", "SNIP"} or bool(
        protocols and all(p.startswith(("ctr-", "cbc-")) for p in protocols)
    )
    duration = item.get("duration")
    return {
        "id": item["id"],
        "title": item.get("title"),
        "webpage_url": item.get("permalink_url"),
        "uploader": user.get("username"),
        "duration": duration / 1000
        if isinstance(duration, (int, float)) and duration >= 0
        else None,
        "view_count": item.get("playback_count"),
        "thumbnails": extractor._extract_thumbnails(item),
        "download_restricted": restricted,
    }


def pinterest_media(file: dict) -> SearchMedia:
    url = validate_url(file["url"])
    suffix = urlsplit(url).path.rsplit(".", 1)[-1].lower()
    if suffix in {"m3u8", "mpd"}:
        # gallery-dl prefers HLS and includes the native progressive MP4
        # fallback. A playlist document is never the requested video.
        url = next(
            (
                validate_url(candidate)
                for candidate in file.get("_fallback", ())
                if urlsplit(candidate).path.lower().endswith(".mp4")
            ),
            url,
        )
        suffix = urlsplit(url).path.rsplit(".", 1)[-1].lower()
    kind = (
        "video" if suffix in {"mp4", "m3u8", "mpd", "webm", "mov"} else "image"
    )
    if suffix in {"mp3", "m4a", "aac", "ogg"}:
        kind = "audio"
    return SearchMedia(url=url, kind=kind)


def pinterest(request: SourceSearchRequest) -> SourceSearchPage:
    from gallery_dl import config, extractor

    config.set(("extractor",), "timeout", 6)
    config.set(("extractor",), "retries", 0)
    source = extractor.find(
        "https://www.pinterest.com/search/pins/?"
        + urlencode({"q": request.query})
    )
    if source is None:
        raise ValueError("search_unavailable")
    source.initialize()
    options = {"query": request.query, "scope": "pins", "rs": "typed"}
    options.update(request.continuation or {})
    response = source.api._call("BaseSearch", options)
    data = response["resource_response"]["data"]
    pins = data["results"] if isinstance(data, dict) else data
    rows = []
    for pin in pins:
        if not isinstance(pin, dict) or pin.get("type") != "pin":
            continue
        files = source._extract_files(pin)
        rows.append(
            SearchResult(
                id=str(pin["id"]),
                title=str(
                    pin.get("title")
                    or pin.get("grid_title")
                    or pin.get("description")
                    or "Pinterest"
                )[:500],
                webpage_url="https://www.pinterest.com/pin/"
                + str(pin["id"])
                + "/",
                creator=str((pin.get("pinner") or {}).get("full_name") or "")[
                    :200
                ]
                or None,
                cover_url=cover_url(
                    {
                        "thumbnail": (
                            (pin.get("images") or {}).get("orig") or {}
                        ).get("url"),
                        "thumbnails": list((pin.get("images") or {}).values()),
                    }
                ),
                media=[
                    pinterest_media(file)
                    for file in files
                    if file.get("url") and not file["url"].startswith("text:")
                ],
            )
        )
    bookmarks = (
        response.get("resource", {}).get("options", {}).get("bookmarks")
    )
    end = (
        not bookmarks
        or bookmarks[0] == "-end-"
        or bookmarks[0].startswith("Y2JOb25lO")
    )
    return SourceSearchPage(
        results=rows, continuation=None if end else {"bookmarks": bookmarks}
    )


def search_options() -> Any:
    return {
        "quiet": True,
        "no_warnings": True,
        "logger": QuietLog(),
        "extract_flat": True,
        "skip_download": True,
        "socket_timeout": 5,
        "retries": 0,
        "extractor_retries": 0,
        # Native SoundCloud public client-id caching avoids fetching its
        # homepage/JS bundle for every new phrase. No account/session is used.
        "cachedir": os.environ.get(
            "PD_SEARCH_CACHE_ROOT", "/tmp/papilio-search-cache"
        ),
        "noplaylist": True,
    }


def search_page(client: Any, request: SourceSearchRequest) -> SourceSearchPage:
    if request.platform == SearchPlatform.PINTEREST:
        return pinterest(request)
    adapter = (
        youtube if request.platform == SearchPlatform.YOUTUBE else soundcloud
    )
    return adapter(client, request)


def main() -> SourceSearchPage:
    resource.setrlimit(resource.RLIMIT_CPU, (12, 12))
    request = SourceSearchRequest.model_validate_json(
        sys.stdin.buffer.read(65537)
    )
    install_public_network()
    logging.disable(logging.CRITICAL)
    from yt_dlp import YoutubeDL

    with YoutubeDL(search_options()) as client:
        return search_page(client, request)


def serve():
    # All source work remains outside the async engine's event loop. Reuse only
    # anonymous metadata connections; never authenticated transfer state.
    install_public_network()
    logging.disable(logging.CRITICAL)
    from yt_dlp import YoutubeDL
    from yt_dlp.extractor.soundcloud import SoundcloudSearchIE
    from yt_dlp.extractor.youtube import YoutubeSearchIE

    with YoutubeDL(search_options()) as client:
        # Load pinned extractor modules before declaring this child ready.
        assert SoundcloudSearchIE and YoutubeSearchIE
        print('{"ready":true}', flush=True)
        for _ in range(128):
            if not select.select([sys.stdin], [], [], 120)[0]:
                break
            line = sys.stdin.buffer.readline(65537)
            if not line:
                break
            if len(line) > 65536 or not line.endswith(b"\n"):
                raise ValueError("search_request_too_large")
            resource.setrlimit(
                resource.RLIMIT_CPU,
                (math.ceil(time.process_time()) + 12, resource.RLIM_INFINITY),
            )
            request = SourceSearchRequest.model_validate_json(line)
            payload = search_page(client, request).model_dump_json()
            if len(payload.encode()) > 1_000_000:
                raise ValueError("search_response_too_large")
            print(payload, flush=True)


if __name__ == "__main__":
    try:
        if sys.argv[1:] == ["--serve"]:
            serve()
        else:
            payload = main().model_dump_json()
            if len(payload.encode()) > 1_000_000:
                raise ValueError("search_response_too_large")
            print(payload)
    except Exception:
        # Neither upstream URLs, guest tokens nor library diagnostics leak.
        print(json.dumps({"error": "search_unavailable"}), flush=True)
        sys.exit(1)
