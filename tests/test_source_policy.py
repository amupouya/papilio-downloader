import socket
from collections import namedtuple
from unittest.mock import AsyncMock, patch

import pytest

from src.config.settings import Runtime
from src.modules.sources.domain.urls import safe_filename, validate_url
from src.modules.sources.infra.direct import (
    DirectTransfer,
    PublicResolver,
    TransferFailed,
)


@pytest.mark.parametrize(
    "url",
    [
        "http://127.0.0.1/file",
        "https://[::1]/file",
        "http://169.254.169.254/",
        "https://10.0.0.1/file",
        "https://user:pass@example.com/file",
        "file:///etc/passwd",
        "https://example.com:8000/file",
    ],
)
def test_private_and_credentialed_urls_are_rejected(url):
    with pytest.raises(ValueError, match="unsafe_url"):
        validate_url(url)


async def test_socket_resolution_rejects_mixed_public_private_answers():
    loop = __import__("asyncio").get_running_loop()
    addresses = [
        (socket.AF_INET, socket.SOCK_STREAM, 6, "", ("8.8.8.8", 443)),
        (socket.AF_INET, socket.SOCK_STREAM, 6, "", ("127.0.0.1", 443)),
    ]
    with patch.object(loop, "getaddrinfo", AsyncMock(return_value=addresses)):
        with pytest.raises(TransferFailed, match="unsafe_url"):
            await PublicResolver().resolve("example.com", 443)


def test_remote_filename_cannot_create_a_path():
    assert safe_filename("https://example.com/..%2F..%2Fsecret") == "secret"
    assert "/" not in safe_filename("https://example.com/file%5Cname")


async def test_disk_pressure_rejects_transfer_before_network(tmp_path):
    config = Runtime(service_key="x" * 32, artifact_root=tmp_path)
    disk = namedtuple("Disk", "total used free")(100, 99, 1)
    with patch(
        "src.modules.sources.infra.direct.shutil.disk_usage", return_value=disk
    ):
        with pytest.raises(TransferFailed, match="storage_full"):
            await DirectTransfer(config).download(
                "job",
                "attempt",
                "https://example.com/file.zip",
                AsyncMock(return_value=True),
            )
