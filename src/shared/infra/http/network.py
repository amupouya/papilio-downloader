import ipaddress
import socket

from aiohttp import TCPConnector, ThreadedResolver
from aiohttp.abc import ResolveResult
from yarl import URL

from src.shared.infra.http.errors import (
    HTTPFailure,
    PublicHTTPError,
)


class PublicURL:
    def __init__(self, ports: frozenset[int] = frozenset({80, 443})) -> None:
        self.ports = ports

    def parse(self, value: str) -> URL:
        """Validate the HTTP authority, preserving the signed request target.

        Args:
            value: Absolute HTTP(S) input.
        Returns:
            The native request URL.
        Raises:
            PublicHTTPError: Invalid HTTP authority or disallowed port.
        """
        if any(ord(ch) <= 32 or ord(ch) == 127 for ch in value):
            raise PublicHTTPError(HTTPFailure.INVALID_URL)
        try:
            url = URL(value, encoded=True)
            host = url.raw_host
            if (
                url.scheme not in {"http", "https"}
                or not host
                or "%" in host
                or url.raw_user is not None
                or url.raw_password is not None
                or url.port not in self.ports
            ):
                raise ValueError
            if not host.isascii():
                url = url.with_host(host.encode("idna").decode("ascii"))
        except ValueError:
            raise PublicHTTPError(HTTPFailure.INVALID_URL) from None
        return url

    def redirect(self, origin: URL, location: str | None) -> URL:
        """Validate one redirect without following it.

        Args:
            origin: URL that returned the redirect.
            location: Response's Location header.
        Returns:
            The absolute destination for the caller to handle.
        Raises:
            PublicHTTPError: Missing, invalid, or private destination.
        """
        if not location:
            raise PublicHTTPError(HTTPFailure.INVALID_REDIRECT)
        try:
            url = self.parse(str(origin.join(URL(location, encoded=True))))
        except (ValueError, PublicHTTPError):
            raise PublicHTTPError(HTTPFailure.INVALID_REDIRECT) from None
        if url.raw_host is not None:
            check_public_ip(url.raw_host)
        return url


def check_public_ip(host: str) -> None:
    """Allow a hostname or public unicast IP. DNS is checked on resolution."""
    try:
        address = ipaddress.ip_address(host)
    except ValueError:
        return
    if isinstance(address, ipaddress.IPv6Address) and address.ipv4_mapped:
        address = address.ipv4_mapped
    if not address.is_global or address.is_multicast or address.is_reserved:
        raise PublicHTTPError(HTTPFailure.UNSAFE_DESTINATION)


class PublicResolver(ThreadedResolver):
    async def resolve(
        self,
        host: str,
        port: int = 0,
        family: socket.AddressFamily = socket.AF_INET,
    ) -> list[ResolveResult]:
        """Reject an entire DNS answer if any connection address is private."""
        addresses = await super().resolve(host, port, family)
        for address in addresses:
            check_public_ip(address["host"])
        return addresses


class PublicConnector(TCPConnector):
    def __init__(self, resolver: PublicResolver, *, limit: int) -> None:
        super().__init__(
            resolver=resolver,
            limit=limit,
            socket_factory=self.open_socket,
        )

    @staticmethod
    def open_socket(
        address: tuple[int, int, int, str, tuple[str, ...]],
    ) -> socket.socket:
        """Check the selected socket address including numeric URL targets."""
        family, kind, protocol, _, destination = address
        check_public_ip(destination[0])
        return socket.socket(family, kind, protocol)
