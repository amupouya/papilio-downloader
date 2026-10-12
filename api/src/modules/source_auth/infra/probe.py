"""Bounded YouTube session verification and Set-Cookie renewal."""

import asyncio
import ipaddress
import re
import socket
import time
from datetime import datetime, timezone
from email.utils import formatdate, parsedate_to_datetime
from http.cookies import SimpleCookie
from urllib.parse import urljoin, urlsplit

import aiohttp
from aiohttp.abc import AbstractResolver, ResolveResult
from pydantic import SecretBytes
from yarl import URL

from src.config.settings import Runtime
from src.modules.source_auth.domain.cookies import parse_export
from src.modules.source_auth.domain.records import (
    ProbeResult,
    SessionCredential,
)


class AuthResolver(AbstractResolver):
    async def resolve(
        self, host: str, port: int = 0, family: int = socket.AF_INET
    ):
        records = await asyncio.get_running_loop().getaddrinfo(
            host, port, type=socket.SOCK_STREAM, family=family
        )
        if not records or any(
            not ipaddress.ip_address(r[4][0]).is_global for r in records
        ):
            raise ValueError("unsafe_url")
        return [
            ResolveResult(
                hostname=host,
                host=str(r[4][0]),
                port=port,
                family=r[0],
                proto=r[2],
                flags=socket.AI_NUMERICHOST,
            )
            for r in records
        ]

    async def close(self):
        pass


def validate_auth_endpoint(url: str) -> str:
    parts = urlsplit(url)
    host = (parts.hostname or "").lower()
    if (
        parts.scheme != "https"
        or parts.username is not None
        or parts.password is not None
        or parts.port not in {None, 443}
        or host
        not in {"www.youtube.com", "youtube.com", "accounts.google.com"}
    ):
        raise ValueError("unsafe_url")
    return url


async def redirect(client, context, params):
    validate_auth_endpoint(
        urljoin(str(params.url), params.response.headers.get("Location", ""))
    )


def export_cookies(jar: aiohttp.CookieJar) -> bytes:
    lines = ["# Netscape HTTP Cookie File"]
    for cookie in jar:
        domain = cookie["domain"]
        if domain != "youtube.com" and not domain.endswith(".youtube.com"):
            continue
        expiration = None
        try:
            if cookie["max-age"]:
                expiration = int(time.time()) + int(cookie["max-age"])
            elif cookie["expires"]:
                expiration = int(
                    parsedate_to_datetime(cookie["expires"]).timestamp()
                )
        except (ValueError, TypeError):
            pass
        lines.append(
            "\t".join(
                [
                    ("#HttpOnly_" if cookie["httponly"] else "")
                    + "."
                    + domain.lstrip("."),
                    "TRUE",
                    cookie["path"] or "/",
                    "TRUE" if cookie["secure"] else "FALSE",
                    str(expiration or 0),
                    cookie.key,
                    cookie.value,
                ]
            )
        )
    return ("\n".join(lines) + "\n").encode()


class YouTubeSessionProbe:
    def __init__(self, config: Runtime):
        self.config = config

    async def verify(self, material: SessionCredential) -> ProbeResult:
        parsed = parse_export(
            material.cookies.get_secret_value(),
            self.config.source_session_max_cookie_bytes,
            datetime.now(timezone.utc).replace(tzinfo=None),
        )
        jar = aiohttp.CookieJar()
        for entry in parsed.entries:
            cookie = SimpleCookie()
            cookie[entry.name] = entry.value
            item = cookie[entry.name]
            item["domain"], item["path"] = entry.domain, entry.path
            item["secure"], item["httponly"] = entry.secure, entry.http_only
            if entry.expires:
                item["expires"] = formatdate(entry.expires, usegmt=True)
            jar.update_cookies(
                cookie, URL(self.config.source_session_probe_url)
            )
        trace = aiohttp.TraceConfig()
        trace.on_request_redirect.append(redirect)
        endpoint = validate_auth_endpoint(self.config.source_session_probe_url)
        try:
            async with aiohttp.ClientSession(
                cookie_jar=jar,
                trust_env=False,
                connector=aiohttp.TCPConnector(
                    resolver=AuthResolver(), use_dns_cache=False
                ),
                timeout=aiohttp.ClientTimeout(
                    total=self.config.source_session_probe_seconds
                ),
                trace_configs=[trace],
            ) as client:
                async with client.get(endpoint, max_redirects=5) as response:
                    if response.status != 200:
                        return ProbeResult("unavailable")
                    try:
                        body = await response.content.readexactly(2_000_001)
                    except asyncio.IncompleteReadError as error:
                        body = error.partial
                    if len(body) > 2_000_000:
                        return ProbeResult("unavailable")
                    if (
                        urlsplit(str(response.url)).hostname or ""
                    ) == "accounts.google.com":
                        return ProbeResult("login_required")
                    match = re.search(rb'"LOGGED_IN"\s*:\s*(true|false)', body)
                    if match is None:
                        return ProbeResult("unavailable")
                    if match[1] == b"false":
                        return ProbeResult("login_required")
                    return ProbeResult(
                        "verified", SecretBytes(export_cookies(jar))
                    )
        except (aiohttp.ClientError, TimeoutError, ValueError, OSError):
            return ProbeResult("unavailable")
