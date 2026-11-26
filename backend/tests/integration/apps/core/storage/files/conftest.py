"""Native SDK integration against a bounded, controlled loopback S3 peer."""

import hashlib
import shutil
import threading
import time
from base64 import b64encode
from collections.abc import Iterator
from dataclasses import dataclass, field
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlsplit
from xml.etree import ElementTree

import pytest
from pydantic import HttpUrl

from src.apps.core.storage.providers.domain.dtos.configs import S3Config


@dataclass
class S3Peer:
    root: Path
    config: S3Config | None = None
    error: tuple[int, str] | None = None
    delay: float = 0
    body_delay: float = 0
    started: threading.Event = field(default_factory=threading.Event)
    content_types: dict[str, str] = field(default_factory=dict)
    requested_keys: list[str] = field(default_factory=list)
    access_keys: list[str] = field(default_factory=list)
    ports: list[int] = field(default_factory=list)
    parts: dict[int, Path] = field(default_factory=dict)
    part_written: threading.Event = field(default_factory=threading.Event)
    aborted: threading.Event = field(default_factory=threading.Event)
    lock: threading.Lock = field(default_factory=threading.Lock)

    def path(self, key: str) -> Path:
        return self.root / hashlib.sha256(key.encode()).hexdigest()


@pytest.fixture
def s3_peer(tmp_path: Path) -> Iterator[S3Peer]:
    peer = S3Peer(tmp_path / "objects")
    peer.root.mkdir()

    class Handler(BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.1"

        def log_message(self, format: str, *args: object) -> None:
            pass

        def error(self, status: int, code: str) -> None:
            body = f"<Error><Code>{code}</Code></Error>".encode()
            self.send_response(status)
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def reply(self, body: bytes = b"", etag: str | None = None) -> None:
            self.send_response(200)
            self.send_header("Content-Length", str(len(body)))
            if etag is not None:
                self.send_header("ETag", etag)
            self.end_headers()
            self.wfile.write(body)

        def do_POST(self) -> None:
            url = urlsplit(self.path)
            if url.query == "uploads":
                self.reply(
                    b"<InitiateMultipartUploadResult><UploadId>test</UploadId>"
                    b"</InitiateMultipartUploadResult>"
                )
                return
            assert parse_qs(url.query) == {"uploadId": ["test"]}
            assert self.headers["If-None-Match"] == "*"
            body = self.rfile.read(int(self.headers["Content-Length"]))
            root = ElementTree.fromstring(body)
            numbers = [
                int(part.text or "")
                for part in root.findall(".//{*}PartNumber")
            ]
            assert numbers == sorted(peer.parts)
            with peer.path(url.path).open("wb") as target:
                for number in numbers:
                    path = peer.parts.pop(number)
                    with path.open("rb") as chunk:
                        shutil.copyfileobj(chunk, target)
                    path.unlink()
            self.reply(b"<CompleteMultipartUploadResult/>")

        def do_DELETE(self) -> None:
            assert parse_qs(urlsplit(self.path).query) == {
                "uploadId": ["test"]
            }
            for path in peer.parts.values():
                path.unlink()
            peer.parts.clear()
            peer.aborted.set()
            self.reply()

        def put_part(self, number: int) -> None:
            body = self.rfile.read(int(self.headers["Content-Length"]))
            checksum = b64encode(hashlib.sha256(body).digest()).decode("ascii")
            assert self.headers["x-amz-checksum-sha256"] == checksum
            path = peer.root / f"part-{number}"
            path.write_bytes(body)
            peer.parts[number] = path
            self.reply(etag=f'"part-{number}"')
            peer.part_written.set()

        def do_PUT(self) -> None:
            query = parse_qs(urlsplit(self.path).query)
            if "partNumber" in query:
                self.put_part(int(query["partNumber"][0]))
                return
            peer.ports.append(self.client_address[1])
            assert self.headers["If-None-Match"] == "*"
            assert self.headers["Authorization"].startswith("AWS4-HMAC-SHA256")
            remaining = int(self.headers["Content-Length"])
            path = peer.path(self.path)
            # A lock belongs to this controlled peer, not application storage.
            with peer.lock:
                digest = hashlib.sha256()
                with path.with_suffix(".partial").open("wb") as output:
                    while remaining:
                        block = self.rfile.read(min(65536, remaining))
                        assert block
                        output.write(block)
                        digest.update(block)
                        remaining -= len(block)
                peer.started.set()
                time.sleep(peer.delay)
                if self.headers.get("x-amz-checksum-sha256") != b64encode(
                    digest.digest()
                ).decode("ascii"):
                    path.with_suffix(".partial").unlink()
                    self.error(400, "BadDigest")
                elif peer.error:
                    path.with_suffix(".partial").unlink()
                    self.error(*peer.error)
                elif path.exists():
                    path.with_suffix(".partial").unlink()
                    self.error(412, "PreconditionFailed")
                else:
                    path.with_suffix(".partial").rename(path)
                    peer.content_types[self.path] = self.headers[
                        "Content-Type"
                    ]
                    self.send_response(200)
                    self.send_header("Content-Length", "0")
                    self.end_headers()

        def do_GET(self) -> None:
            peer.ports.append(self.client_address[1])
            peer.requested_keys.append(self.path)
            authorization = self.headers["Authorization"]
            peer.access_keys.append(
                authorization.partition("Credential=")[2].partition("/")[0]
            )
            peer.started.set()
            time.sleep(peer.delay)
            if peer.error:
                self.error(*peer.error)
            else:
                path = peer.path(self.path)
                if path.exists():
                    self.send_response(200)
                    self.send_header(
                        "Content-Length", str(path.stat().st_size)
                    )
                    self.end_headers()
                    time.sleep(peer.body_delay)
                    try:
                        with path.open("rb") as source:
                            shutil.copyfileobj(source, self.wfile, 65536)
                    except (BrokenPipeError, ConnectionResetError):
                        pass
                else:
                    self.error(404, "NoSuchKey")

    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    host, port = server.server_address[:2]
    peer.config = S3Config(
        bucket="test-bucket",
        aws_access_key_id="test-key",
        aws_secret_access_key="test-secret",
        endpoint_url=HttpUrl(f"http://{host}:{port}"),
        region_name="us-east-1",
        addressing_style="path",
    )
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        yield peer
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=5)


@pytest.fixture
def s3_config(s3_peer: S3Peer) -> S3Config:
    assert s3_peer.config is not None
    return s3_peer.config
