import os
import time
from uuid import uuid4

from src.config.settings import Runtime
from src.modules.storage.infra.files import LocalArtifacts


def test_cleanup_preserves_active_recent_and_unowned_files(tmp_path):
    files = LocalArtifacts(
        Runtime(service_key="x" * 32, artifact_root=tmp_path)
    )
    active = f"{uuid4()}-{uuid4()}"
    old = f"{uuid4()}-{uuid4()}"
    recent = f"{uuid4()}-{uuid4()}"
    paths = [tmp_path / f"{stem}.dat" for stem in (active, old, recent)]
    for path in paths:
        path.write_bytes(b"media")
    unowned = tmp_path / "operator.dat"
    unowned.write_bytes(b"private")
    for path in (*paths[:2], unowned):
        os.utime(path, (time.time() - 601,) * 2)
    assert files.sweep((active,)) == 1
    assert paths[0].exists() and paths[2].exists() and unowned.exists()
    assert not paths[1].exists()


def test_cleanup_unlinks_symlink_without_removing_target(tmp_path):
    target = tmp_path / "keep"
    target.mkdir()
    (target / "private").write_bytes(b"keep")
    link = tmp_path / f"{uuid4()}-{uuid4()}.items"
    link.symlink_to(target, target_is_directory=True)
    os.utime(link, (time.time() - 601,) * 2, follow_symlinks=False)
    files = LocalArtifacts(
        Runtime(service_key="x" * 32, artifact_root=tmp_path)
    )
    assert files.sweep(()) == 1
    assert (target / "private").exists()


def test_stale_attempts_are_returned_for_archiving_without_deletion(tmp_path):
    files = LocalArtifacts(
        Runtime(service_key="x" * 32, artifact_root=tmp_path)
    )
    job, token = str(uuid4()), str(uuid4())
    artifact = tmp_path / f"{job}-{token}.dat"
    artifact.write_bytes(b"media")
    os.utime(artifact, (time.time() - 601,) * 2)

    attempts = files.stale((), limit=5, age_seconds=300)

    assert len(attempts) == 1
    assert (attempts[0].id, attempts[0].token) == (job, token)
    assert artifact.read_bytes() == b"media"
