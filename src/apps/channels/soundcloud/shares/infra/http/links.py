from src.shared.http.interfaces.links import IPublicLinkExpander


class SoundCloudShareLinks:
    def __init__(self, links: IPublicLinkExpander) -> None:
        self.links = links

    async def resolve(self, code: str) -> str:
        """Expand a provider share link to its canonical source URL."""
        url = await self.links.expand(
            f"https://on.soundcloud.com/{code}",
            aliases=("on.soundcloud.com",),
            destinations=(
                "soundcloud.com",
                "www.soundcloud.com",
                "m.soundcloud.com",
            ),
        )
        return url
