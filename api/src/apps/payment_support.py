"""Operator-only local shell access to durable payment support requests."""

import argparse
import asyncio
import json

from dishka import make_async_container

from src.config.providers import task_providers
from src.config.settings import load_settings
from src.modules.billing.app.tips import TipCommands


async def inspect(offset: int) -> None:
    container = make_async_container(*task_providers(load_settings()))
    try:
        async with container() as scope:
            rows = await (await scope.get(TipCommands)).support_page(offset)
            print(
                json.dumps(
                    {
                        "requests": rows,
                        "next_offset": offset + 100
                        if len(rows) == 100
                        else None,
                    },
                    default=str,
                    ensure_ascii=False,
                )
            )
    finally:
        await container.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--offset", type=int, default=0)
    asyncio.run(inspect(parser.parse_args().offset))
