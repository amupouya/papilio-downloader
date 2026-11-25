from src.apps.channels.radiojavan.shares.domain.targets import ShareKind
from src.shared.http.interfaces.links import IPublicLinkExpander


class RadioJavanShareLinks:
    def __init__(self, links: IPublicLinkExpander) -> None:
        self.links = links

    async def resolve(self, code: str, *, variant: ShareKind) -> str:
        """Expand a provider share link to its canonical source URL."""
        url = await self.links.expand(
            f"https://rj.app/{variant}/{code}",
            aliases=("rj.app", "www.rj.app"),
            destinations=(
                "play.radiojavan.com",
                "www.radiojavan.com",
                "radiojavan.com",
            ),
        )
        return url
