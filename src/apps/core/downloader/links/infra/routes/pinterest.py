from src.apps.core.downloader.links.domain.enums.operations import (
    LinkOperation as Op,
)
from src.apps.core.downloader.links.domain.errors import LinkError
from src.apps.core.downloader.links.domain.results.addresses import LinkAddress
from src.apps.core.downloader.links.domain.results.targets import LinkTarget
from src.apps.core.downloader.links.infra.routes.identities import (
    LinkIdentity,
)
from src.shared.enums.channels import DownloadChannel


class PinterestLinkParser:
    hosts = (
        "pinterest.com",
        "pin.it",
        "pinterest.co.uk",
        "pinterest.ca",
        "pinterest.de",
        "pinterest.fr",
        "pinterest.es",
        "pinterest.it",
        "pinterest.com.au",
        "pinterest.jp",
        "pinterest.com.mx",
        "pinterest.com.br",
        "pinterest.ch",
        "pinterest.at",
        "pinterest.pt",
        "pinterest.cl",
        "pinterest.nz",
        "jp.pinterest.com",
        "uk.pinterest.com",
        "de.pinterest.com",
        "fr.pinterest.com",
        "es.pinterest.com",
        "it.pinterest.com",
        "br.pinterest.com",
        "ca.pinterest.com",
        "au.pinterest.com",
    )

    _CODE = r"[A-Za-z0-9_-]{1,48}"

    @classmethod
    def parse(cls, address: LinkAddress) -> LinkTarget:
        channel = DownloadChannel.PINTEREST
        if address.host == "pin.it":
            match address.parts:
                case [code]:
                    return LinkTarget(
                        channel,
                        Op.SHORT_LINK,
                        address.url,
                        LinkIdentity.require(code, cls._CODE),
                    )
            raise LinkError("unsupported_pinterest_link")
        match address.parts:
            case ["pin", code] | ["pin", code, "sent"]:
                operation, key = Op.PIN, LinkIdentity.require(code, cls._CODE)
            case ["search"] | ["search", "pins"]:
                operation, key = (
                    Op.SEARCH,
                    LinkIdentity.search_query(address.parameter("q")),
                )
            case _:
                raise LinkError("unsupported_pinterest_link")
        return LinkTarget(channel, operation, address.url, key)
