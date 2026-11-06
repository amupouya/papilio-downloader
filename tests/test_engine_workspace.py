from uuid import uuid4

import pytest

from src.modules.storage.infra.transient_workspace import TransientWorkspace


def test_workspace_refuses_delivery_artifacts_before_claiming_directory(
    tmp_path,
):
    path = tmp_path / f"{uuid4()}-{uuid4()}.dat"
    path.write_bytes(b"preserve delivery evidence")
    with pytest.raises(ValueError, match="invalid_transient_workspace"):
        TransientWorkspace(tmp_path).reset()
    assert path.read_bytes() == b"preserve delivery evidence"


def test_workspace_lock_prevents_resetting_a_running_extractor(tmp_path):
    first = TransientWorkspace(tmp_path)
    first.reset()
    path = tmp_path / f"{uuid4()}-{uuid4()}.work"
    path.mkdir()
    (path / "partial.dat").write_bytes(b"active transfer")
    second = TransientWorkspace(tmp_path)
    try:
        with pytest.raises(BlockingIOError):
            second.reset()
        assert (path / "partial.dat").is_file()
    finally:
        first.close()
    second.reset()
    try:
        assert not path.exists()
    finally:
        second.close()


def test_workspace_reclaims_only_its_own_attempts_without_following_links(
    tmp_path,
):
    root = tmp_path / "scratch"
    workspace = TransientWorkspace(root)
    workspace.reset()
    workspace.close()
    outside = tmp_path / "preserve.dat"
    outside.write_bytes(b"other application data")
    link = root / f"{uuid4()}-{uuid4()}.dat"
    link.symlink_to(outside)
    directory = root / f"{uuid4()}-{uuid4()}.work"
    directory.mkdir()
    (directory / "download.part").write_bytes(b"temporary")
    workspace.reset()
    try:
        assert not link.exists() and not directory.exists()
        assert outside.read_bytes() == b"other application data"
    finally:
        workspace.close()
