import asyncio
import json
import os
import time

import pytest
from papilio.infra.db.transaction import active_transaction

from downloader_contracts.access import DOWNLOAD_CHANNEL
from downloader_contracts.reminders import MembershipResult
from src.config.settings import Runtime
from src.modules.downloads.infra.membership import DownloadMembershipGateway
from tests.integration.test_native_persistence import container as container

pytestmark = pytest.mark.integration


async def test_membership_precedes_native_admission_quota_and_outbox(
    client, monkeypatch
):
    runtime = await client._transport.app.state.dishka_container.get(Runtime)
    runtime.required_download_channel = DOWNLOAD_CHANNEL
    status = "nonmember"

    async def membership(self, owner, channel):
        assert active_transaction() is None
        assert owner == 123 and channel == DOWNLOAD_CHANNEL
        return MembershipResult(status=status)

    monkeypatch.setattr(DownloadMembershipGateway, "membership", membership)
    body = {
        "owner_id": 123,
        "request_key": "gate:1",
        "url": "https://example.com/a.mp4",
    }
    try:
        before = (await client.get("/internal/usage/123")).json()
        rejected = await client.post("/internal/jobs", json=body)
        assert rejected.status_code == 409
        assert rejected.json()["error"]["message"] == "membership_required"
        assert (await client.get("/internal/jobs/123")).json() == []
        assert (await client.get("/internal/usage/123")).json() == before
        status = "member"
        accepted = await client.post("/internal/jobs", json=body)
        assert accepted.status_code == 200
        duplicate = await client.post("/internal/jobs", json=body)
        assert duplicate.json()["id"] == accepted.json()["id"]
        assert len((await client.get("/internal/jobs/123")).json()) == 1
        status = "unavailable"
        body["request_key"] = "gate:2"
        assert (
            await client.post("/internal/jobs", json=body)
        ).status_code == 409
        assert len((await client.get("/internal/jobs/123")).json()) == 1
    finally:
        runtime.required_download_channel = None


@pytest.mark.skipif(
    os.environ.get("PD_RUN_CAPACITY_BENCHMARK") != "1",
    reason="Opt-in isolated HTTP/MySQL admission measurement",
)
async def test_thousand_member_burst_is_bounded_without_hidden_waiters(
    client, monkeypatch
):
    runtime = await client._transport.app.state.dishka_container.get(Runtime)
    runtime.required_download_channel = DOWNLOAD_CHANNEL

    async def membership(self, owner, channel):
        assert active_transaction() is None
        await asyncio.sleep(0)
        return MembershipResult(status="member")

    monkeypatch.setattr(DownloadMembershipGateway, "membership", membership)
    slots = asyncio.Semaphore(16)
    durations = []

    async def admit(index):
        async with slots:
            started = time.monotonic()
            response = await client.post(
                "/internal/jobs",
                json={
                    "owner_id": 10000 + index,
                    "request_key": "burst:1",
                    "url": f"https://example.com/{index}.mp4",
                },
            )
            durations.append(time.monotonic() - started)
            return response

    try:
        started = time.monotonic()
        results = await asyncio.gather(*(admit(i) for i in range(1000)))
        elapsed = time.monotonic() - started
        accepted = [r for r in results if r.status_code == 200]
        rejected = [r for r in results if r.status_code == 409]
        assert len(accepted) == runtime.queue_capacity
        assert len(accepted) + len(rejected) == 1000
        assert all(r.json()["error"]["message"] == "busy" for r in rejected)
        durations.sort()
        print(
            json.dumps(
                {
                    "scope": (
                        "isolated native HTTP/MySQL admission; "
                        "membership controlled; no transfers/Telegram sends"
                    ),
                    "requests": 1000,
                    "concurrency": 16,
                    "accepted": len(accepted),
                    "busy": len(rejected),
                    "seconds": elapsed,
                    "p95_ms": durations[950] * 1000,
                    "p99_ms": durations[990] * 1000,
                }
            )
        )
    finally:
        runtime.required_download_channel = None
