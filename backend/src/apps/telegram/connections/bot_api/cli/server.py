from asyncio import run
from collections.abc import Callable
from os import environ, execvpe
from pathlib import Path
from typing import Annotated, cast

import typer
from dishka import AsyncContainer
from papilio.errors.exceptions import ConflictException, NotFoundException

from src.apps.telegram.connections.bot_api.app.interfaces.credentials import (
    IBotAPISettings,
)
from src.apps.telegram.connections.bot_api.domain.results.credentials import (
    BotAPICredentials,
)
from src.shared.cli import CLI

cli = typer.Typer(no_args_is_help=True, help="Run the local Telegram Bot API.")


async def _read(container: AsyncContainer) -> BotAPICredentials:
    try:
        async with container() as scope:
            settings = await scope.get(IBotAPISettings)
            credentials = await settings.credentials()
    finally:
        await container.close()
    return credentials


@cli.command("run-bot-api")
def run_bot_api(
    ctx: typer.Context,
    data_dir: Annotated[Path, typer.Option(file_okay=False)] = Path(
        "var/telegram-bot-api"
    ),
    port: Annotated[int, typer.Option(min=1, max=65535)] = 8081,
) -> None:
    """Start the installed Bot API server using its database credentials."""
    resources = cast(Callable[[], CLI], ctx.obj)()
    try:
        credentials = run(_read(resources.container))
        data_dir.mkdir(parents=True, exist_ok=True)
        args = (
            "telegram-bot-api",
            "--local",
            "--http-ip-address=127.0.0.1",
            f"--http-port={port}",
            f"--dir={data_dir.resolve()}",
        )
        env = environ.copy()
        env["TELEGRAM_API_ID"] = str(credentials.api_id)
        env["TELEGRAM_API_HASH"] = credentials.api_hash.get_secret_value()
        execvpe(args[0], args, env)
    except (ConflictException, NotFoundException) as error:
        typer.echo(error.message, err=True)
        raise typer.Exit(2) from None
    except OSError:
        typer.echo("Could not launch the local Telegram Bot API.", err=True)
        raise typer.Exit(2) from None
