from asyncio import run
from collections.abc import Callable
from hashlib import sha256
from pathlib import Path
from typing import cast

import typer
from dishka import AsyncContainer
from pydantic import SecretStr

from src.apps.channels.youtube.videos.app.interfaces.downloads import (
    IYouTubeVideos,
)
from src.apps.channels.youtube.videos.domain.dtos.downloads import VideoRequest
from src.apps.channels.youtube.videos.domain.enums.pages import VideoPage
from src.apps.channels.youtube.videos.domain.errors import VideoDownloadError
from src.apps.core.downloader.credentials.app.interfaces.cookies import (
    IYouTubeCredentials,
)
from src.apps.core.downloader.credentials.domain.cookies import YouTubeCookies
from src.apps.core.downloader.credentials.domain.errors import CredentialError
from src.apps.core.downloader.links.app.interfaces.links import (
    ILinkInspectionService,
)
from src.apps.core.downloader.links.domain.enums.operations import (
    LinkOperation,
)
from src.apps.core.downloader.links.domain.errors import LinkError
from src.shared.cli import CLI
from src.shared.enums.channels import DownloadChannel
from src.shared.infra.http.errors import PublicHTTPError

cli = typer.Typer(no_args_is_help=True, help="Manage YouTube source sessions.")


async def _register(container: AsyncContainer, source: SecretStr) -> int:
    try:
        async with container() as scope:
            credentials = await scope.get(IYouTubeCredentials)
            result = await credentials.register(source)
            return result
    finally:
        await container.close()


async def _check(container: AsyncContainer, link: str) -> tuple[int, str]:
    try:
        links = await container.get(ILinkInspectionService)
        target = links.resolve(link)
        if (
            target.channel is not DownloadChannel.YOUTUBE
            or target.operation
            not in {LinkOperation.VIDEO, LinkOperation.SHORTS}
            or target.identity is None
        ):
            raise CredentialError("youtube_video_link_required")
        page = (
            VideoPage.SHORTS
            if target.operation is LinkOperation.SHORTS
            else VideoPage.WATCH
        )
        async with container() as scope:
            credentials = await scope.get(IYouTubeCredentials)
            session = await credentials.load()
        downloads = await container.get(IYouTubeVideos)
        digest = sha256()
        size = 0
        request = VideoRequest(video_id=target.identity, max_height=480)
        async with downloads.open(request, page=page, session=session) as body:
            async for chunk in body.chunks:
                digest.update(chunk)
                size += len(chunk)
        return size, digest.hexdigest()
    finally:
        await container.close()


@cli.command("import-youtube")
def import_youtube(ctx: typer.Context, file: Path) -> None:
    """Import only YouTube cookies from a local Netscape export."""
    try:
        with file.open("rb") as stream:
            data = stream.read(YouTubeCookies.max_import_bytes + 1)
        if len(data) > YouTubeCookies.max_import_bytes:
            raise CredentialError("youtube_cookie_file_too_large")
        source = SecretStr(data.decode("utf-8-sig"))
    except (OSError, UnicodeError):
        typer.echo("youtube_cookie_file_unreadable", err=True)
        raise typer.Exit(2) from None
    except CredentialError as error:
        typer.echo(str(error), err=True)
        raise typer.Exit(2) from None

    try:
        resources = cast(Callable[[], CLI], ctx.obj)()
        identifier = run(_register(resources.container, source))
    except OSError:
        typer.echo("credential_database_unavailable", err=True)
        raise typer.Exit(2) from None
    except CredentialError as error:
        typer.echo(str(error), err=True)
        raise typer.Exit(2) from None
    resources.console.print(f"YouTube credential #{identifier} registered.")


@cli.command("check-youtube")
def check_youtube(ctx: typer.Context, link: str) -> None:
    """Download a YouTube test video through the stored operator session."""
    resources = cast(Callable[[], CLI], ctx.obj)()
    try:
        size, digest = run(_check(resources.container, link))
    except PublicHTTPError as error:
        typer.echo(error.code.value, err=True)
        raise typer.Exit(2) from None
    except (CredentialError, VideoDownloadError, LinkError) as error:
        typer.echo(str(error), err=True)
        raise typer.Exit(2) from None
    resources.console.print(f"Verified {size} bytes with SHA-256 {digest}")
