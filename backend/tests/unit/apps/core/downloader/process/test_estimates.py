from datetime import UTC, datetime, timedelta

import pytest

from src.apps.core.downloader.process.domain.results.samples import (
    TransferProgress,
)
from src.apps.core.downloader.process.domain.timing import TransferTiming

pytestmark = pytest.mark.unit


def test_estimate_uses_both_rates_and_requires_measurements() -> None:
    now = datetime.now(UTC)
    sample = TransferProgress(
        position=1,
        total_bytes=1000,
        received_bytes=500,
        uploaded_bytes=400,
        download_rate=100.0,
        upload_rate=50.0,
        observed_at=now,
    )

    assert TransferTiming.complete_in(sample) == 12
    assert (
        TransferTiming.complete_in(
            TransferProgress(1, None, 500, 400, 100.0, 50.0, now)
        )
        is None
    )
    assert (
        TransferTiming.complete_in(
            TransferProgress(1, 1000, 500, 400, 100.0, None, now)
        )
        is None
    )
    assert (
        TransferTiming.complete_in(
            TransferProgress(1, 1000, 1000, 1000, 100.0, 50.0, now)
        )
        is None
    )
    assert TransferTiming.is_live(sample, now + timedelta(seconds=2))
    assert not TransferTiming.is_live(sample, now + timedelta(minutes=1))
