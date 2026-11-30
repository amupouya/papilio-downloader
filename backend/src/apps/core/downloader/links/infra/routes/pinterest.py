from src.apps.core.downloader.links.domain.enums.operations import (
    LinkOperation as Op,
)
from src.apps.core.downloader.links.domain.errors import LinkError
from src.apps.core.downloader.links.domain.models.addresses import LinkAddress
from src.apps.core.downloader.links.domain.models.events import LinkTarget
from src.apps.core.downloader.links.infra.routes.identities import (
    LinkIdentity,
)
from src.shared.enums.channels import DownloadChannel


class PinterestLinkParser:
    hosts = (
        "pinterest.com",
        "pin.it",
        "api.pinterest.com",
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
        match address.host, address.parts:
            case ("pin.it", [code]) | (
                "api.pinterest.com",
                ["url_shortener", code, "redirect"],
            ):
                operation = Op.SHORT_LINK
                key = LinkIdentity.require(code, cls._CODE)
            case (("pin.it" | "api.pinterest.com"), _):
                raise LinkError("unsupported_pinterest_link")
            case _, (["pin", code] | ["pin", code, "sent"]):
                operation, key = Op.PIN, LinkIdentity.require(code, cls._CODE)
            case _, (["search"] | ["search", "pins"]):
                operation, key = (
                    Op.SEARCH,
                    LinkIdentity.search_query(
                        LinkIdentity.parameter(address, "q")
                    ),
                )
            case _:
                raise LinkError("unsupported_pinterest_link")
        return LinkTarget(channel, operation, address.url, key)
