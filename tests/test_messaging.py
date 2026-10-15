import asyncio
from typing import Any

from src.modules.messaging.inbox.public import (
    consume,
    current_attempt_token,
)


def test_consumer_attempt_tokens_are_isolated_between_concurrent_runs():
    async def scenario():
        started = {key: asyncio.Event() for key in ("first", "second")}
        release = asyncio.Event()
        observed = {}

        class Inbox:
            async def begin(self, id, group):
                assert group == "test.group"
                return f"token:{id}"

            async def finish(self, id, group, token):
                assert token == f"token:{id}"

            async def retry(self, *_args):
                raise AssertionError("unexpected retry")

        class Consumer:
            def __init__(self):
                self.inbox = Inbox()

            @consume("test.group")
            async def run(self: Any, id: str):
                started[id].set()
                await release.wait()
                observed[id] = current_attempt_token()

        consumer = Consumer()
        first = asyncio.create_task(consumer.run("first"))
        second = asyncio.create_task(consumer.run("second"))
        await asyncio.gather(*(event.wait() for event in started.values()))
        release.set()
        await asyncio.gather(first, second)

        assert observed == {
            "first": "token:first",
            "second": "token:second",
        }
        assert current_attempt_token() is None

    asyncio.run(scenario())
