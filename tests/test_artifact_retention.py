import os
import time
from uuid import uuid4

import pytest

from src.config.settings import Runtime
from src.modules.downloads.app.artifact_retention import archive_candidate
from src.modules.downloads.domain.records import JobRecord, PlaylistInput
from src.modules.storage.infra.files import LocalArtifacts


@pytest.mark.parametrize(
    "url",
    [
        "https://www.youtube.com/watch?v=jNQXAC9IVRw",
        "https://youtu.be/jNQXAC9IVRw",
        "https://www.instagram.com/reel/abc/",
        "https://soundcloud.com/artist/track",
        "https://open.spotify.com/track/3n3Ppam7vgaVa1iaRUc9Lp",
        "https://spotify.link/abc",
        "https://x.com/author/status/123",
        "https://t.co/abc",
        "https://pin.it/abc",
        "https://vm.tiktok.com/abc",
        "https://rj.app/abc",
    ],
)
def test_known_sources_keep_archive_eligibility(url):
    assert archive_candidate(JobRecord("job", 123, url, "completed"))


@pytest.mark.parametrize(
    "url",
    [
        "https://unknown.example/video.mp4",
        "https://short.example/abc",
        "https://youtube.com.unknown.example/watch?v=jNQXAC9IVRw",
    ],
)
def test_resolved_source_metadata_cannot_authorize_unknown_input_archive(url):
    assert not archive_candidate(
        JobRecord(
            "job",
            123,
            url,
            "completed",
            source_url="https://www.youtube.com/watch?v=jNQXAC9IVRw",
            media={"provider": "youtube"},
        )
    )


def test_mixed_playlist_cannot_archive_unknown_members():
    known = "https://www.youtube.com/watch?v=jNQXAC9IVRw"
    job = JobRecord(
        "job",
        123,
        known,
        "completed",
        playlist=PlaylistInput(
            "playlist", "Mix", 1, (known, "https://unknown.example/video")
        ),
    )
    assert not archive_candidate(job)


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
