"""Socket boundary for isolated Python extractor processes."""

import socket

from src.modules.sources.domain.urls import public_address


def install_public_network() -> None:
    resolve = socket.getaddrinfo
    base = socket.socket

    def checked_resolve(host, port, *args, **kwargs):
        addresses = resolve(host, port, *args, **kwargs)
        if not addresses or any(
            not public_address(str(entry[4][0])) for entry in addresses
        ):
            raise OSError("unsafe_url")
        return addresses

    class PublicSocket(base):
        def connect(self, address):
            if self.family not in {socket.AF_INET, socket.AF_INET6}:
                raise OSError("unsafe_url")
            if not public_address(str(address[0])) or address[1] not in {
                80,
                443,
            }:
                raise OSError("unsafe_url")
            return super().connect(address)

        def connect_ex(self, address):
            self.connect(address)
            return 0

    socket.getaddrinfo = checked_resolve
    socket.socket = PublicSocket
