from anyio import fail_after
from pydantic import ValidationError
from yarl import URL

from src.apps.channels.threads.posts.infra.http.documents import (
    ThreadsPostDocument,
)
from src.apps.channels.threads.posts.infra.http.mappers import (
    ThreadsPostMapper,
)
from src.apps.channels.threads.posts.infra.http.schemas import Post
from src.shared.infra.http.client import PublicHTTPClient
from src.shared.infra.http.errors import PublicHTTPError
from src.shared.infra.http.streams import body_chunks
from src.shared.media.errors import MediaSourceError
from src.shared.media.results import MediaCollection


class ThreadsPostGateway:
    origin = URL("https://www.threads.com")
    preview_agent = "Googlebot"

    def __init__(self, http: PublicHTTPClient) -> None:
        self.http = http

    async def read(self, code: str) -> MediaCollection:
        """Read the public preview and resolve only the requested post."""
        url = self.origin / "t" / code
        document = ThreadsPostDocument(code)
        try:
            with fail_after(12):
                async with self.http.open(
                    str(url),
                    follow_redirects=True,
                    user_agent=self.preview_agent,
                ) as response:
                    if (
                        response.status != 200
                        or response.url.origin() != self.origin
                    ):
                        raise MediaSourceError("threads_post_unavailable")
                    body = b"".join(
                        [
                            chunk
                            async for chunk in body_chunks(
                                response, max_bytes=4 * 1024 * 1024
                            )
                        ]
                    )
        except TimeoutError:
            raise MediaSourceError("catalogue_timeout") from None
        except PublicHTTPError as error:
            raise MediaSourceError(error.code.value) from None
        document.feed(body.decode("utf-8", errors="replace"))
        if document.post is None:
            raise MediaSourceError("threads_post_unavailable")
        try:
            post = Post.model_validate(document.post)
        except ValidationError:
            raise MediaSourceError("invalid_threads_post") from None
        return ThreadsPostMapper.collection(post)
