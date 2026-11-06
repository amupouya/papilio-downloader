import asyncio
import json
import os
import subprocess
import sys
import time
from types import SimpleNamespace
from unittest.mock import AsyncMock
from uuid import uuid4

import pytest

from src.config.settings import Runtime
from src.modules.storage.app.cleanup import ArtifactCleanup
from src.modules.storage.domain.retention import ArtifactDisposition
from src.modules.storage.infra.activity import ArtifactActivity
from src.modules.storage.infra.files import LocalArtifacts
from src.modules.storage.infra.transient_workspace import TransientWorkspace


def old(path):
    os.utime(path, (time.time() - 601,) * 2)


@pytest.mark.parametrize("suffix", ["work", "part", "dat", "items"])
def test_sweep_cannot_remove_active_attempt_in_another_process(
    tmp_path, suffix
):
    job, token = str(uuid4()), str(uuid4())
    path = tmp_path / f"{job}-{token}.{suffix}"
    if suffix in {"work", "items"}:
        path.mkdir()
        (path / "download.part").write_bytes(b"live transfer")
    else:
        path.write_bytes(b"live transfer")
    old(path)
    code = """import sys
from pathlib import Path
from src.modules.storage.public import ArtifactActivity
with ArtifactActivity(Path(sys.argv[1])).process_hold(*sys.argv[2:]):
    print('ready',flush=True)
    sys.stdin.readline()
"""
    child = subprocess.Popen(
        [sys.executable, "-c", code, str(tmp_path), job, token],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        text=True,
        env={"PYTHONPATH": os.pathsep.join(sys.path)},
    )
    files = LocalArtifacts(
        Runtime(service_key="x" * 32, artifact_root=tmp_path)
    )
    try:
        assert child.stdout.readline().strip() == "ready"
        # Simulate an empty DB snapshot and an old directory timestamp.
        assert files.sweep(()) == 0
        assert files.stale((), 5, 300) == ()
        files.remove(job, token)
        assert path.exists()
        # Kernel locks release on death; orphan reclamation still works.
        child.kill()
        child.wait(timeout=5)
        assert files.sweep(()) == 1
        assert not path.exists()
    finally:
        if child.poll() is None:
            child.kill()
        child.communicate(timeout=5)


async def test_writer_wait_is_async_and_cancellation_closes_lease(
    tmp_path,
):
    job, token = str(uuid4()), str(uuid4())
    path = tmp_path / f"{job}-{token}.part"
    path.write_bytes(b"orphan")
    old(path)
    activity = ArtifactActivity(tmp_path)
    entered = asyncio.Event()

    async def writing():
        async with activity.hold(job, token):
            entered.set()
            await asyncio.Event().wait()

    with activity.deleting(job, token) as allowed:
        assert allowed
        writer = asyncio.create_task(writing())
        await asyncio.sleep(0.06)
        assert not entered.is_set() and not writer.done()
    await asyncio.wait_for(entered.wait(), timeout=1)
    files = LocalArtifacts(
        Runtime(service_key="x" * 32, artifact_root=tmp_path)
    )
    assert await asyncio.to_thread(files.sweep, ()) == 0
    writer.cancel()
    with pytest.raises(asyncio.CancelledError):
        await writer
    assert await asyncio.to_thread(files.sweep, ()) == 1


async def test_sweep_rechecks_authoritative_state_after_stale_snapshot(
    tmp_path,
):
    job, token = str(uuid4()), str(uuid4())
    path = tmp_path / f"{job}-{token}.dat"
    path.write_bytes(b"unconfirmed Telegram send")
    old(path)
    policy = SimpleNamespace(
        disposition=AsyncMock(return_value=ArtifactDisposition.RETAIN)
    )
    files = LocalArtifacts(
        Runtime(service_key="x" * 32, artifact_root=tmp_path)
    )
    cleanup = ArtifactCleanup(files, retention=policy)
    assert await cleanup.sweep(()) == 0
    assert path.exists()
    policy.disposition.assert_awaited_once_with(job, token)
    policy.disposition.return_value = ArtifactDisposition.REMOVE
    assert await cleanup.sweep(()) == 1
    assert not path.exists()


async def test_policy_error_never_authorizes_deletion(tmp_path):
    path = tmp_path / f"{uuid4()}-{uuid4()}.part"
    path.write_bytes(b"must survive database outage")
    old(path)
    cleanup = ArtifactCleanup(
        LocalArtifacts(Runtime(service_key="x" * 32, artifact_root=tmp_path)),
        retention=SimpleNamespace(disposition=AsyncMock(side_effect=OSError)),
    )
    with pytest.raises(OSError):
        await cleanup.sweep(())
    assert path.exists()


async def test_cancelled_sweep_finishes_its_locked_disk_work(tmp_path):
    path = tmp_path / f"{uuid4()}-{uuid4()}.part"
    path.write_bytes(b"expired partial")
    old(path)
    entered, release = asyncio.Event(), asyncio.Event()

    async def policy(id, token):
        entered.set()
        await release.wait()
        return ArtifactDisposition.REMOVE

    cleanup = ArtifactCleanup(
        LocalArtifacts(Runtime(service_key="x" * 32, artifact_root=tmp_path)),
        retention=SimpleNamespace(disposition=policy),
    )
    task = asyncio.create_task(cleanup.sweep(()))
    try:
        await asyncio.wait_for(entered.wait(), timeout=1)
        task.cancel()
        await asyncio.sleep(0.02)
        assert not task.done() and path.exists()
        release.set()
        with pytest.raises(asyncio.CancelledError):
            await task
        assert not path.exists()
    finally:
        release.set()


def test_workspace_restart_preserves_orphan_child_until_its_lease_closes(
    tmp_path,
):
    workspace = TransientWorkspace(tmp_path)
    workspace.reset()
    workspace.close()
    job, token = str(uuid4()), str(uuid4())
    scratch = tmp_path / f"{job}-{token}.work"
    scratch.mkdir()
    (scratch / "media.part").write_bytes(b"child still running")
    with ArtifactActivity(tmp_path).process_hold(job, token):
        with pytest.raises(RuntimeError, match="transient_workspace_busy"):
            workspace.reset()
        assert scratch.is_dir()
    workspace.reset()
    try:
        assert not scratch.exists()
    finally:
        workspace.close()


def test_activity_rejects_symlink_lock_directory(tmp_path):
    outside = tmp_path / "outside"
    outside.mkdir()
    root = tmp_path / "artifacts"
    root.mkdir()
    (root / ".artifact-locks").symlink_to(outside, target_is_directory=True)
    with pytest.raises(ValueError, match="invalid_artifact_locks"):
        with ArtifactActivity(root).process_hold(str(uuid4()), str(uuid4())):
            pytest.fail("symlink lock was accepted")
    assert not list(outside.iterdir())


def test_isolated_extractor_holds_lease_without_its_parent_worker(tmp_path):
    job, token = str(uuid4()), str(uuid4())
    stem = f"{job}-{token}"
    scratch = tmp_path / f"{stem}.work"
    scratch.mkdir()
    (scratch / "media.part").write_bytes(b"orphan child still writing")
    old(scratch)
    code = """import time
from src.modules.sources.infra import extract_child

def downloading(**options):
    print('ready',flush=True)
    time.sleep(120)

extract_child.main=downloading
extract_child.run()
"""
    child = subprocess.Popen(
        [sys.executable, "-c", code],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        text=True,
        env={"PYTHONPATH": os.pathsep.join(sys.path)},
    )
    try:
        child.stdin.write(
            json.dumps({"root": str(scratch), "artifact_attempt": stem})
        )
        child.stdin.close()
        child.stdin = None
        assert child.stdout.readline().strip() == "ready"
        files = LocalArtifacts(
            Runtime(service_key="x" * 32, artifact_root=tmp_path)
        )
        assert files.sweep(()) == 0 and scratch.is_dir()
    finally:
        child.kill()
        child.communicate(timeout=5)
