import asyncio
import shutil
import socket
import subprocess
import sys
import wave
from uuid import uuid4

import pytest

from src.config.settings import Runtime
from src.modules.sources.infra.extract import ExtractorProcess
from src.modules.sources.infra.extract_child import verify_media
from src.modules.sources.infra.network import install_public_network
from src.modules.sources.infra.unknown_extract import UnknownExtractorProcess


def test_child_network_rejects_private_socket_and_mixed_dns(monkeypatch):
    original_socket, original_resolve = socket.socket, socket.getaddrinfo
    monkeypatch.setattr(socket, "socket", original_socket)
    monkeypatch.setattr(socket, "getaddrinfo", original_resolve)
    with monkeypatch.context() as local:
        local.setattr(
            socket,
            "getaddrinfo",
            lambda *a, **k: [
                (socket.AF_INET, socket.SOCK_STREAM, 6, "", ("8.8.8.8", 443)),
                (
                    socket.AF_INET,
                    socket.SOCK_STREAM,
                    6,
                    "",
                    ("127.0.0.1", 443),
                ),
            ],
        )
        try:
            install_public_network()
            with pytest.raises(OSError, match="unsafe_url"):
                socket.getaddrinfo("mixed.example", 443)
            with socket.socket() as client:
                with pytest.raises(OSError, match="unsafe_url"):
                    client.connect(("127.0.0.1", 80))
                with pytest.raises(OSError, match="unsafe_url"):
                    client.connect(("8.8.8.8", 3306))
        finally:
            socket.socket = original_socket
            socket.getaddrinfo = original_resolve


@pytest.mark.parametrize("engine", [ExtractorProcess, UnknownExtractorProcess])
async def test_cancel_kills_extractor_and_does_not_forward_secrets(
    tmp_path, monkeypatch, engine
):
    spawn = subprocess.Popen
    child = None

    def stalled(args, **kwargs):
        nonlocal child
        assert args[2] == engine.child_module
        assert "PD_BOT_TOKEN" not in kwargs["env"]
        assert "PD_DATABASE_URL" not in kwargs["env"]
        assert "PD_SOURCE_SESSION_KEY" not in kwargs["env"]
        child = spawn(
            [sys.executable, "-c", "import time; time.sleep(30)"], **kwargs
        )
        return child

    monkeypatch.setenv("PD_BOT_TOKEN", "private-test-value")
    monkeypatch.setenv("PD_DATABASE_URL", "private-test-value")
    monkeypatch.setenv("PD_SOURCE_SESSION_KEY", "private-test-value")
    monkeypatch.setattr(subprocess, "Popen", stalled)
    config = Runtime(service_key="x" * 32, artifact_root=tmp_path)
    owner_loop = asyncio.get_running_loop()

    async def cancel(size):
        assert asyncio.get_running_loop() is owner_loop
        return False

    with pytest.raises(ValueError, match="cancelled"):
        await engine(config).download(
            str(uuid4()),
            str(uuid4()),
            "https://www.youtube.com/watch?v=jNQXAC9IVRw",
            cancel,
        )
    assert child is not None and child.returncode is not None
    assert not list(tmp_path.iterdir())


@pytest.mark.skipif(shutil.which("ffprobe") is None, reason="ffprobe required")
def test_short_preview_cannot_pass_as_complete_track(tmp_path):
    path = tmp_path / "sample.wav"
    with wave.open(str(path), "wb") as audio:
        audio.setnchannels(1)
        audio.setsampwidth(2)
        audio.setframerate(8000)
        audio.writeframes(b"\x00\x00" * 16000)
    verify_media(path, 2)
    with pytest.raises(ValueError, match="incomplete_file"):
        verify_media(path, 30)


async def test_child_failure_status_reaches_parent_without_private_text(
    tmp_path, monkeypatch, caplog
):
    import json

    spawn = subprocess.Popen
    result = {
        "error": "source_unavailable",
        "diagnostic": {
            "reason": "http_error",
            "http_status": 403,
            "url": "https://private.example/?token=private-secret",
        },
    }

    def failed(args, **kwargs):
        return spawn(
            [sys.executable, "-c", "print(" + repr(json.dumps(result)) + ")"],
            **kwargs,
        )

    monkeypatch.setattr(subprocess, "Popen", failed)
    config = Runtime(service_key="x" * 32, artifact_root=tmp_path)
    job = str(uuid4())

    async def progress(snapshot):
        return True

    with pytest.raises(ValueError, match="source_unavailable"):
        await ExtractorProcess(config).download(
            job, str(uuid4()), "https://public.example/video", progress
        )
    assert "job=" + job in caplog.text
    assert "stage=extractor reason=http_error http_status=403" in caplog.text
    assert "private" not in caplog.text
    assert not list(tmp_path.iterdir())
