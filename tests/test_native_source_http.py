import logging
import socket
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import pytest
from yt_dlp.networking import Request
from yt_dlp.networking.exceptions import HTTPError, RequestError

from src.modules.sources.infra import native_http
from src.modules.sources.infra.native_http import NativeHTTPRH
from src.modules.sources.infra.network import install_public_network


@pytest.fixture
def source_http(monkeypatch):
    calls = []
    clients = []

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def do_HEAD(self):
            self.do_GET()

        def do_POST(self):
            self.do_GET()

        def do_GET(self):
            calls.append((self.command, self.path, dict(self.headers)))
            if self.path in {"/redirect", "/cookie", "/cross", "/post"}:
                self.send_response(303 if self.path == "/post" else 302)
                target = (
                    "http://other.test/video"
                    if self.path == "/cross"
                    else "/video"
                )
                self.send_header("Location", target)
                if self.path == "/cookie":
                    self.send_header("Set-Cookie", "anonymous=ok; Path=/")
                self.end_headers()
                return
            if self.path in {"/private", "/loop"}:
                self.send_response(302)
                self.send_header(
                    "Location",
                    "http://127.0.0.1/private"
                    if self.path == "/private"
                    else "/loop",
                )
                self.end_headers()
                return
            data = (
                b"x" * (9 * 1024 * 1024)
                if self.path == "/large-page"
                else b"0123456789"
            )
            self.send_response(403 if self.path == "/denied" else 200)
            if self.path != "/stream":
                self.send_header("Content-Length", str(len(data)))
            if self.path == "/compressed":
                self.send_header("Content-Encoding", "gzip")
            self.end_headers()
            if self.command != "HEAD":
                try:
                    self.wfile.write(data)
                except (BrokenPipeError, ConnectionResetError):
                    pass

    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    original = native_http.http.client.HTTPConnection

    def connection(host, port, **options):
        assert host in {"public.test", "other.test"}
        assert port == 80
        client = original("127.0.0.1", server.server_port, **options)
        clients.append(client)
        return client

    monkeypatch.setattr(native_http.http.client, "HTTPConnection", connection)
    try:
        yield calls, clients
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=5)


def handler(**options):
    return NativeHTTPRH(logger=logging.getLogger("test"), **options)


def test_native_stream_preserves_signed_target_and_closes_socket(source_http):
    calls, clients = source_http
    url = "http://public.test/video?sig=a%2Fb%2Bc&case=Xx#fragment"
    with handler().send(Request(url)) as response:
        assert response.read(4) == b"0123"
        assert response.read() == b"456789"
    assert calls[0][1] == "/video?sig=a%2Fb%2Bc&case=Xx"
    assert calls[0][2]["Accept-Encoding"] == "identity"
    assert response.closed and all(c.sock is None for c in clients)


def test_native_redirect_anonymous_cookie_and_head(source_http):
    calls, clients = source_http
    with handler().send(Request("http://public.test/cookie")) as response:
        assert response.url == "http://public.test/video"
        assert response.read() == b"0123456789"
    assert calls[1][2]["Cookie"] == "anonymous=ok"
    head = handler()
    head.response_limit = 1
    with head.send(
        Request("http://public.test/video", method="HEAD")
    ) as response:
        assert response.read() == b""
    assert all(c.sock is None for c in clients)


def test_native_cross_origin_redirect_removes_credentials(source_http):
    calls, clients = source_http
    request = Request(
        "http://public.test/cross",
        headers={
            "Authorization": "Bearer fixture",
            "Cookie": "private=fixture",
            "Host": "wrong.test",
        },
    )
    with handler().send(request) as response:
        assert response.read() == b"0123456789"
    assert calls[0][2]["Authorization"] == "Bearer fixture"
    assert "Authorization" not in calls[1][2]
    assert "Cookie" not in calls[1][2]
    assert all(c.sock is None for c in clients)


def test_native_post_redirect_drops_body_headers(source_http):
    calls, _ = source_http
    with handler().send(
        Request(
            "http://public.test/post",
            data=b"request",
            headers={"Content-Type": "application/json"},
        )
    ) as response:
        response.read()
    assert [c[0] for c in calls] == ["POST", "GET"]
    assert "Content-Type" not in calls[1][2]
    assert "Content-Length" not in calls[1][2]


@pytest.mark.parametrize("path", ["/video", "/stream"])
def test_native_response_limits_announced_and_streamed_bytes(
    source_http, path
):
    _, clients = source_http
    client = handler()
    client.response_limit = 8
    with pytest.raises(RequestError, match="too_large"):
        with client.send(Request("http://public.test" + path)) as response:
            assert response.read(4) == b"0123"
            assert response.read(4) == b"4567"
            response.read(4)
    assert all(c.sock is None for c in clients)


@pytest.mark.parametrize("path", ["/private", "/loop", "/compressed"])
def test_native_refuses_unsafe_redirects_loops_and_compressed_body(
    source_http, path
):
    calls, clients = source_http
    with pytest.raises((ValueError, RequestError)):
        handler().send(Request("http://public.test" + path))
    assert len(calls) == (7 if path == "/loop" else 1)
    assert all(c.sock is None for c in clients)


def test_native_http_error_retains_status_without_retry(source_http):
    calls, clients = source_http
    with pytest.raises(HTTPError) as error:
        handler().send(Request("http://public.test/denied"))
    assert error.value.status == 403
    error.value.response.close()
    assert len(calls) == 1 and all(c.sock is None for c in clients)


def test_native_whole_page_read_has_an_independent_memory_bound(source_http):
    _, clients = source_http
    with handler().send(Request("http://public.test/large-page")) as response:
        with pytest.raises(RequestError, match="too_large"):
            response.read()
        assert response.closed
    assert all(c.sock is None for c in clients)


@pytest.mark.parametrize(
    "options", [{"verify": False}, {"proxies": {"https": "http://proxy:80"}}]
)
def test_native_never_disables_tls_or_uses_an_extra_proxy(options):
    with pytest.raises(RequestError, match="unsafe_url"):
        handler(**options).send(Request("https://public.test/video"))


def test_native_transport_cannot_bypass_mixed_public_private_dns(monkeypatch):
    original_socket, original_resolve = socket.socket, socket.getaddrinfo
    monkeypatch.setattr(socket, "socket", original_socket)
    monkeypatch.setattr(socket, "getaddrinfo", original_resolve)
    try:
        monkeypatch.setattr(
            socket,
            "getaddrinfo",
            lambda *a, **kw: [
                (socket.AF_INET, socket.SOCK_STREAM, 6, "", ("8.8.8.8", 80)),
                (socket.AF_INET, socket.SOCK_STREAM, 6, "", ("127.0.0.1", 80)),
            ],
        )
        install_public_network()
        with pytest.raises(OSError, match="unsafe_url"):
            handler().send(Request("http://public.test/video"))
    finally:
        socket.socket, socket.getaddrinfo = original_socket, original_resolve
