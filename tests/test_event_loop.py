import asyncio
import threading
from collections import namedtuple
from pathlib import Path
from uuid import uuid4

import pytest

from src.config.settings import Runtime
from src.modules.sources.infra.direct import DirectTransfer
from src.modules.storage.app.cleanup import ArtifactCleanup
from src.modules.storage.infra.files import LocalArtifacts


async def test_slow_disk_check_keeps_event_loop_responsive(
    tmp_path, monkeypatch
):
    release = threading.Event()
    observed = []
    disk = namedtuple("Disk", "total used free")(1, 1, 0)

    def slow_check(path):
        observed.append(release.wait(timeout=0.5))
        return disk

    monkeypatch.setattr(
        "src.modules.sources.infra.direct.shutil.disk_usage", slow_check
    )
    timer = asyncio.get_running_loop().call_later(0.02, release.set)
    config = Runtime(service_key="x" * 32, artifact_root=tmp_path)

    async def progress(size):
        return True

    try:
        with pytest.raises(ValueError, match="storage_full"):
            await DirectTransfer(config).download(
                str(uuid4()),
                str(uuid4()),
                "https://example.com/file",
                progress,
            )
        assert observed == [True], "Disk I/O prevented the loop callback"
    finally:
        timer.cancel()
        release.set()


async def test_cancelled_cleanup_finishes_disk_work_before_return(
    tmp_path, monkeypatch
):
    id, token = str(uuid4()), str(uuid4())
    target = tmp_path / f"{id}-{token}.dat"
    target.write_bytes(b"complete artifact")
    release, completed = threading.Event(), threading.Event()
    unlink = Path.unlink
    loop = asyncio.get_running_loop()
    task = None

    def slow_unlink(path, *args, **kwargs):
        if path == target:
            assert task is not None
            loop.call_soon_threadsafe(task.cancel)
            assert release.wait(timeout=1)
        result = unlink(path, *args, **kwargs)
        if path == target:
            completed.set()
        return result

    monkeypatch.setattr(Path, "unlink", slow_unlink)
    cleanup = ArtifactCleanup(
        LocalArtifacts(Runtime(service_key="x" * 32, artifact_root=tmp_path))
    )
    timer = loop.call_later(0.05, release.set)
    task = asyncio.create_task(cleanup.remove(id, token))
    try:
        with pytest.raises(asyncio.CancelledError):
            await task
        assert completed.is_set()
        assert not target.exists()
    finally:
        timer.cancel()
        release.set()
