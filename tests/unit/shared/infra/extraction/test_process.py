import pytest
from anyio import Event, create_task_group, fail_after

from src.shared.infra.extraction.process import ExtractorProcess

pytestmark = pytest.mark.unit


async def test_independent_extractions_do_not_wait_for_the_first_worker() -> (
    None
):
    both_started = Event()
    release = Event()
    entered: list[str] = []

    class ControlledProcess(ExtractorProcess):
        async def _run(self, worker: str, request: str) -> bytearray:
            entered.append(request)
            if len(entered) == 2:
                both_started.set()
            await release.wait()
            return bytearray(b"{}")

    process = ControlledProcess()
    async with create_task_group() as workers:
        workers.start_soon(process.exchange, "worker", "first")
        workers.start_soon(process.exchange, "worker", "second")
        with fail_after(1):
            await both_started.wait()
        release.set()
    assert set(entered) == {"first", "second"}
