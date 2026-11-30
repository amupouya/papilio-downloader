"""Run selected offline seeds after migrations."""

import argparse
import asyncio
from collections.abc import Awaitable, Callable

from papilio.core.config import DatabaseConfig, get_settings
from papilio.infra.db.connection import DBConnection
from papilio.infra.db.uow import PGUnitOfWork

from scripts.seed.registry import registered_seeds


async def run_seeds(
    config: DatabaseConfig,
    seeds: dict[str, Callable[[PGUnitOfWork], Awaitable[int]]],
) -> dict[str, int]:
    database = DBConnection(
        dsn=config.dsn,
        pool_size=config.pool_size,
        max_overflow=config.max_overflow,
        pool_timeout=config.pool_timeout,
        pool_recycle=config.pool_recycle,
        uow_factory=PGUnitOfWork,
    )
    results = {}
    try:
        async with database.uow() as unit, unit.transaction():
            for key, seed in seeds.items():
                results[key] = await seed(unit)
    finally:
        await database.dispose()
    return results


def main() -> None:
    seeds = registered_seeds()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("targets", nargs="*", help="Group or module keys")
    parser.add_argument("--list", action="store_true")
    args = parser.parse_args()
    for target in args.targets:
        if not any(
            key == target or key.startswith(target + ".") for key in seeds
        ):
            parser.error(f"Unknown seed target: {target}")
    if args.targets:
        seeds = {
            key: seed
            for key, seed in seeds.items()
            if any(
                key == target or key.startswith(target + ".")
                for target in args.targets
            )
        }
    if args.list:
        print(*seeds, sep="\n")
    else:
        config = get_settings().db
        if config is None:
            parser.error("The selected configuration has no db section")
        for key, inserted in asyncio.run(run_seeds(config, seeds)).items():
            print(f"{key}: {inserted} inserted")


if __name__ == "__main__":
    main()
