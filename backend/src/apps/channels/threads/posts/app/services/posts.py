from src.apps.channels.threads.posts.app.interfaces.reads import (
    IThreadsPostGateway,
)
from src.apps.channels.threads.posts.domain.identities import check_post_code
from src.shared.media.results import MediaCollection


class ThreadsPosts:
    def __init__(self, gateway: IThreadsPostGateway) -> None:
        self.gateway = gateway

    async def post(self, code: str) -> MediaCollection:
        """Read the attachments of a public post in their published order.

        Args:
            code: Threads post shortcode.
        Returns:
            The post's original media renditions available from Threads.
        """
        check_post_code(code)
        result = await self.gateway.read(code)
        return result
