from hashlib import sha256
from pathlib import Path

import pytest
from anyio import BrokenResourceError
from anyio.streams.file import FileReadStream

from src.apps.core.storage.files.infra.content.reader import CHUNK_SIZE
from src.apps.core.storage.files.infra.content.staging import FileStager
from src.apps.core.storage.files.infra.native.xor import xor_chunk

pytestmark = pytest.mark.unit


def test_xor_is_independent_of_read_boundaries() -> None:
    nonce = bytes(range(32))
    data = b"\x00abcdef" * 15
    masked = xor_chunk(data, nonce, 0)
    assert masked == bytes(
        value ^ nonce[i % 32] for i, value in enumerate(data)
    )
    assert (
        xor_chunk(data[:7], nonce, 0) + xor_chunk(data[7:], nonce, 7) == masked
    )
    assert xor_chunk(masked, nonce, 0) == data


@pytest.mark.parametrize(
    "nonce, offset", [(b"", 0), (bytes(31), 0), (bytes(32), -1)]
)
def test_xor_rejects_invalid_nonce_or_offset(
    nonce: bytes, offset: int
) -> None:
    with pytest.raises(ValueError):
        xor_chunk(b"data", nonce, offset)


@pytest.mark.asyncio
@pytest.mark.parametrize("size", [0, CHUNK_SIZE, CHUNK_SIZE + 437])
async def test_stored_bytes_hash_and_round_trip(
    tmp_path: Path, size: int
) -> None:
    clear = tmp_path / "input"
    payload = (b"file bytes" * (size // 10 + 1))[:size]
    clear.write_bytes(payload)
    stager = FileStager(directory=tmp_path)
    async with (
        await FileReadStream.from_path(clear) as source,
        stager.stage(source, max_bytes=size) as staged,
    ):
        stored = staged.path.read_bytes()
        assert staged.sha256 == sha256(stored).hexdigest()
        assert staged.size_bytes == len(stored) == size
        assert len(bytes.fromhex(staged.nonce)) == 32
        assert stored == xor_chunk(payload, bytes.fromhex(staged.nonce), 0)
        async with stager.open(staged) as reader:
            assert b"".join([chunk async for chunk in reader]) == payload

        damaged_files = [stored + b"x"]
        if stored:
            damaged_files += [
                stored[:-1],
                stored[:-1] + bytes([stored[-1] ^ 1]),
            ]
        for damaged in damaged_files:
            staged.path.write_bytes(damaged)
            async with stager.open(staged) as reader:
                with pytest.raises(BrokenResourceError):
                    _ = [chunk async for chunk in reader]

    assert not staged.path.exists()
