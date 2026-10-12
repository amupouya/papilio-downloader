import hashlib
from uuid import uuid4
from zipfile import ZipFile

import pytest
from pydantic import SecretStr

from downloader_bot.config.settings import BotSettings
from downloader_bot.infra.artifacts import SharedArtifactReader
from downloader_contracts.api import DeliveryRequest
from src.config.settings import Runtime
from src.modules.storage.domain.collections import CollectionMember
from src.modules.storage.infra.collections import LocalCollections


def archive(tmp_path, names):
    id, token = str(uuid4()), str(uuid4())
    path = tmp_path / f"{id}-{token}.dat"
    with ZipFile(path, "w") as z:
        for name, content in names:
            z.writestr(name, content)
    path.with_suffix(".sha256").write_text(
        hashlib.sha256(path.read_bytes()).hexdigest()
    )
    return id, token, path


def test_owned_collection_materializes_ordered_members_for_native_sends(
    tmp_path,
):
    id, token, path = archive(
        tmp_path, [("media-1.mp4", b"first"), ("media-2.mp3", b"second")]
    )
    members = (
        CollectionMember("media-1.mp4", "one.mp4", 5),
        CollectionMember("media-2.mp3", "two.mp3", 6),
    )
    result = LocalCollections(
        Runtime(service_key="x" * 32, artifact_root=tmp_path)
    ).materialize(id, token, path.stat().st_size, members)
    reader = SharedArtifactReader(
        BotSettings(
            token=SecretStr("test"),
            service_key=SecretStr("x" * 32),
            artifact_root=tmp_path,
        )
    )
    first = DeliveryRequest(
        id=id,
        token=token,
        owner_id=123,
        filename=result[0].filename,
        bytes=5,
        item_index=0,
        total_items=2,
    )
    assert reader.verified_path(first).read_bytes() == b"first"
    second = first.model_copy(
        update={"item_index": 1, "bytes": 6, "filename": "two.mp3"}
    )
    assert reader.verified_path(second).read_bytes() == b"second"
    assert path.suffix == ".dat" and all(
        r.filename.endswith((".mp3", ".mp4")) for r in result
    )


@pytest.mark.parametrize("name,size", [("../escape.mp4", 3), ("file.mp4", 8)])
def test_unsafe_or_mismatched_member_never_becomes_a_sendable_artifact(
    tmp_path, name, size
):
    id, token, path = archive(tmp_path, [(name, b"bad"), ("two.mp4", b"ok")])
    spec = (
        CollectionMember(name, "one.mp4", size),
        CollectionMember("two.mp4", "two.mp4", 2),
    )
    with pytest.raises(ValueError):
        LocalCollections(
            Runtime(service_key="x" * 32, artifact_root=tmp_path)
        ).materialize(id, token, path.stat().st_size, spec)
    assert not (tmp_path / f"{id}-{token}.items").exists()


async def test_source_port_keeps_members_without_exposing_cookie_material(
    tmp_path,
):
    from pydantic import SecretBytes

    from src.modules.sources.app.transfers import SourceTransfers
    from src.modules.sources.domain.artifacts import SourceFile, SourceMember

    members = (
        SourceMember("one.mp4", "one.mp4", 5),
        SourceMember("two.mp4", "two.mp4", 6),
    )

    class Extractor:
        async def download(self, *args):
            return SourceFile(
                100,
                "collection",
                renewed_cookies=SecretBytes(b"private-session"),
                members=members,
            )

    extractor = Extractor()
    sources = SourceTransfers(
        None,
        extractor,
        None,
        Runtime(service_key="x" * 32, artifact_root=tmp_path),
    )

    async def progress(snapshot):
        return True

    result = await sources.download(
        str(uuid4()),
        str(uuid4()),
        "https://www.instagram.com/p/BQ0eAlwhDrw/",
        progress,
    )
    assert result.members == members and result.renewed_cookies is None
