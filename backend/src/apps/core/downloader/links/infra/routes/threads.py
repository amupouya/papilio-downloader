from src.apps.core.downloader.links.domain.enums.operations import (
    LinkOperation,
)
from src.apps.core.downloader.links.domain.errors import LinkError
from src.apps.core.downloader.links.domain.models.addresses import LinkAddress
from src.apps.core.downloader.links.domain.models.events import LinkTarget
from src.apps.core.downloader.links.infra.routes.identities import LinkIdentity
from src.shared.enums.channels import DownloadChannel


class ThreadsLinkParser:
    hosts = ("threads.com", "threads.net", "m.threads.com", "m.threads.net")

    @classmethod
    def parse(cls, address: LinkAddress) -> LinkTarget:
        """Classify a Threads post or an opaque share code."""
        operation = LinkOperation.POST
        match address.parts:
            case [owner, "post", code] | [
                owner,
                "post",
                code,
                "embed" | "media",
            ] if owner.startswith("@"):
                LinkIdentity.require(owner, r"@[A-Za-z0-9._]{1,30}")
            case ["t", code] | ["t", code, "embed"]:
                pass
            case ["share", code]:
                operation = LinkOperation.REDIRECT
            case _:
                raise LinkError("unsupported_threads_link")
        identity = LinkIdentity.require(code, r"[A-Za-z0-9_-]{1,32}")
        path = "share" if operation is LinkOperation.REDIRECT else "t"
        return LinkTarget(
            DownloadChannel.THREADS,
            operation,
            f"https://www.threads.com/{path}/{identity}",
            identity,
        )
