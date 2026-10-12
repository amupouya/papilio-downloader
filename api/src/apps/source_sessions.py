"""Operator-only import, verification and safe session status output."""

import argparse
import asyncio
import json
from pathlib import Path

from dishka import make_async_container
from pydantic import SecretBytes

from src.config.providers import task_providers
from src.config.settings import load_settings
from src.modules.source_auth.app.sessions import SourceSessions
from src.modules.source_auth.domain.records import SessionFailure


async def execute(args) -> None:
    settings = load_settings()
    container = make_async_container(*task_providers(settings))
    try:
        async with container() as request:
            sessions = await request.get(SourceSessions)
            if args.action == "import":
                if args.file is None:
                    raise SessionFailure("cookie_file_required")
                path = Path(args.file)
                if (
                    path.stat().st_size
                    > settings.downloader.source_session_max_cookie_bytes
                ):
                    raise SessionFailure("invalid_cookie_export")
                raw = await asyncio.to_thread(path.read_bytes)
                await sessions.import_cookie(
                    args.provider, args.account, SecretBytes(raw)
                )
            record = await sessions.status(args.provider, args.account)
            if record is None:
                raise SessionFailure("source_account_not_found")
            if args.action == "check":
                await sessions.check(record.id)
                record = await sessions.status(args.provider, args.account)
                assert record is not None
            if args.action == "disable":
                await sessions.disable(args.provider, args.account)
                record = await sessions.status(args.provider, args.account)
                assert record is not None
            print(
                json.dumps(
                    {
                        "id": record.id,
                        "provider": record.provider,
                        "account": record.alias,
                        "version": record.version,
                        "status": record.status,
                        "expires_at": record.expires_at,
                        "last_checked_at": record.last_checked_at,
                        "last_verified_at": record.last_verified_at,
                        "last_error": record.last_error,
                        "next_check_at": record.next_check_at,
                    },
                    default=str,
                )
            )
    finally:
        await container.close()


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "action", choices=("import", "status", "check", "disable")
    )
    parser.add_argument("--provider", required=True, choices=("youtube",))
    parser.add_argument("--account", required=True)
    parser.add_argument("--file")
    try:
        asyncio.run(execute(parser.parse_args()))
    except SessionFailure as error:
        raise SystemExit(str(error)) from None


if __name__ == "__main__":
    main()
