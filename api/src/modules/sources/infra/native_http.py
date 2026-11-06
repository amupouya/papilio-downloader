"""Stdlib HTTP transport for the isolated, unauthenticated page engine.

The child installs its public DNS/socket boundary before importing this module.
No external downloader or network stack bypasses that boundary.
"""

import http.client
from urllib.parse import urljoin, urlsplit
from urllib.request import Request as CookieRequest

from yt_dlp.networking._urllib import UrllibRH
from yt_dlp.networking.common import Response
from yt_dlp.networking.exceptions import HTTPError, RequestError

from src.modules.sources.domain.urls import validate_url


class NativeResponse(Response):
    def __init__(self, connection, response, url: str, limit: int):
        self.connection = connection
        self.remaining = limit
        super().__init__(
            response,
            url,
            response.headers,
            status=response.status,
            reason=response.reason,
        )

    def read(self, amt: int | None = None) -> bytes:
        # Whole-page/API reads have a separate memory bound. Media downloaders
        # stream fixed-size blocks against the caller's per-response byte cap.
        if amt is None or amt < 0:
            budget = min(self.remaining, 8 * 1024 * 1024)
            size = budget + 1
        else:
            budget = self.remaining
            size = min(amt, budget + 1)
        result = super().read(size)
        if len(result) > budget:
            self.close()
            raise RequestError("too_large")
        self.remaining -= len(result)
        return result

    def close(self):
        try:
            super().close()
        finally:
            self.connection.close()


class NativeHTTPRH(UrllibRH):
    response_limit = 2_000_065_536

    def _send(self, request):
        # The standalone engine uses its fenced WARP namespace, never an
        # engine-supplied proxy or disabled certificate verification.
        if (
            not self.verify
            or any(self._get_proxies(request).values())
            or any(self._client_cert.values())
            or self.legacy_ssl_support
            or request.extensions.get("legacy_ssl")
        ):
            raise RequestError("unsafe_url")
        url = validate_url(request.url)
        headers = {
            key: value
            for key, value in self._get_headers(request).items()
            if key.lower() not in {"accept-encoding", "host"}
        }
        headers["Accept-Encoding"] = "identity"
        jar = self._get_cookiejar(request)
        method, data = request.method, request.data
        for _ in range(7):
            parts = urlsplit(validate_url(url))
            connection = (
                http.client.HTTPSConnection
                if parts.scheme == "https"
                else http.client.HTTPConnection
            )
            client = connection(
                parts.hostname or "",
                parts.port or (443 if parts.scheme == "https" else 80),
                timeout=self._calculate_timeout(request),
            )
            try:
                cookie_request = CookieRequest(
                    url, data=data, headers=headers, method=method
                )
                jar.add_cookie_header(cookie_request)
                outgoing = headers.copy()
                cookie = cookie_request.get_header("Cookie")
                if cookie:
                    outgoing["Cookie"] = cookie
                target = (parts.path or "/") + (
                    "?" + parts.query if parts.query else ""
                )
                client.request(method, target, body=data, headers=outgoing)
                response = client.getresponse()
                jar.extract_cookies(response, cookie_request)
                if response.status in {301, 302, 303, 307, 308}:
                    location = response.getheader("Location")
                    if not location:
                        raise RequestError("source_unavailable")
                    target_url = validate_url(urljoin(url, location))
                    destination = urlsplit(target_url)
                    if (destination.scheme, destination.netloc) != (
                        parts.scheme,
                        parts.netloc,
                    ):
                        headers = {
                            key: value
                            for key, value in headers.items()
                            if key.lower() not in {"authorization", "cookie"}
                        }
                    if (response.status == 303 and method != "HEAD") or (
                        response.status in {301, 302} and method == "POST"
                    ):
                        method, data = "GET", None
                        headers = {
                            key: value
                            for key, value in headers.items()
                            if key.lower()
                            not in {"content-type", "content-length"}
                        }
                    response.close()
                    client.close()
                    url = target_url
                    continue
                if response.getheader(
                    "Content-Encoding", "identity"
                ).lower() not in {
                    "identity",
                    "",
                }:
                    raise RequestError("source_unavailable")
                length = response.getheader("Content-Length")
                if (
                    method != "HEAD"
                    and length
                    and length.isdecimal()
                    and int(length) > self.response_limit
                ):
                    raise RequestError("too_large")
                result = NativeResponse(
                    client, response, url, self.response_limit
                )
                if response.status >= 400:
                    raise HTTPError(result)
                return result
            except HTTPError:
                raise
            except Exception:
                client.close()
                raise
        raise RequestError("source_unavailable")
