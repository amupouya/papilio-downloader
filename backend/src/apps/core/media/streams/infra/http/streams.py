from asyncio import timeout
from collections.abc import AsyncGenerator
from contextlib import aclosing, asynccontextmanager

from aiohttp import ClientResponse

from src.apps.core.media.streams.domain.errors import ManifestError
from src.apps.core.media.streams.domain.models.manifests import (
    ByteRange,
    StreamManifest,
    StreamTrack,
)
from src.apps.core.media.streams.infra.manifests.dash import (
    DASHManifestReader,
)
from src.apps.core.media.streams.infra.manifests.hls import (
    HLSManifestReader,
)
from src.shared.enums.manifests import ManifestFormat
from src.shared.infra.http.client import PublicHTTPClient
from src.shared.infra.http.errors import HTTPFailure, PublicHTTPError
from src.shared.infra.http.media import HTML_TYPES
from src.shared.infra.http.streams import body_chunks
from src.shared.media.errors import MediaSourceError

_MAX_MANIFEST_BYTES = 1024 * 1024


class ManifestTransfer:
    def __init__(self, http: PublicHTTPClient) -> None:
        self.http = http
        self.dash = DASHManifestReader(http.urls)

    async def inspect(
        self, url: str, *, kind: ManifestFormat, user_agent: str | None = None
    ) -> StreamManifest:
        """Read a bounded manifest and return its tracks or master variants.

        Args:
            url: Absolute URL of a public HLS or DASH manifest.
            kind: Manifest format indicated by the source.
            user_agent: Agent required by the selected media source.
        Returns:
            Parsed tracks or variants in source order.
        Raises:
            ManifestError: Invalid or unsupported manifest.
            MediaSourceError: Invalid public destination, response, or body.
        """
        try:
            async with self.http.open(
                url, follow_redirects=True, user_agent=user_agent
            ) as response:
                if response.status != 200:
                    raise PublicHTTPError(
                        HTTPFailure.HTTP_ERROR, status=response.status
                    )
                origin = response.url
                data = b"".join(
                    [
                        chunk
                        async for chunk in body_chunks(
                            response, max_bytes=_MAX_MANIFEST_BYTES
                        )
                    ]
                )
            if kind is ManifestFormat.HLS:
                result = HLSManifestReader.read(data, origin, self.http.urls)
            else:
                result = self.dash.read(data, origin)
        except PublicHTTPError as error:
            raise MediaSourceError(error.code.value) from None
        return result

    @asynccontextmanager
    async def open(
        self,
        track: StreamTrack,
        *,
        max_bytes: int,
        user_agent: str | None = None,
    ) -> AsyncGenerator[AsyncGenerator[bytes]]:
        """Borrow the original initialization and media bytes of one track.

        Args:
            track: Ordered selection from a previously inspected manifest.
            max_bytes: Aggregate byte limit for the track.
            user_agent: Agent required by the selected media source.
        Yields:
            A bounded iterator covering all segments, in source order.
        Raises:
            ManifestError: Empty track, invalid segment, or incomplete range.
            MediaSourceError: The transfer failed or exceeded the limit.
            ValueError: The byte limit is nonpositive.
        """
        if max_bytes < 1:
            raise ValueError("max_bytes must be positive")
        if not track.segments:
            raise ManifestError("empty_track")
        async with aclosing(
            self._segments(track, max_bytes, user_agent)
        ) as chunks:
            yield chunks

    async def _segments(
        self, track: StreamTrack, max_bytes: int, user_agent: str | None
    ) -> AsyncGenerator[bytes]:
        remaining = max_bytes
        try:
            async with timeout(300):
                for segment in track.segments:
                    selected = segment.byte_range
                    length = selected.length if selected else remaining
                    if remaining <= 0 or length > remaining:
                        raise PublicHTTPError(HTTPFailure.FILE_TOO_LARGE)
                    header = None
                    if selected:
                        end = selected.start + selected.length - 1
                        header = f"bytes={selected.start}-{end}"
                    async with self.http.open(
                        segment.url,
                        follow_redirects=True,
                        byte_range=header,
                        user_agent=user_agent,
                    ) as response:
                        self._check_segment(response, selected)
                        received = 0
                        async for chunk in body_chunks(
                            response, max_bytes=length
                        ):
                            received += len(chunk)
                            yield chunk
                        if selected and received != selected.length:
                            raise ManifestError("incomplete_segment_range")
                        remaining -= received
        except TimeoutError:
            raise ManifestError("stream_timeout") from None
        except PublicHTTPError as error:
            raise MediaSourceError(error.code.value) from None

    @staticmethod
    def _check_segment(
        response: ClientResponse, selected: ByteRange | None
    ) -> None:
        status = 206 if selected else 200
        if response.status != status:
            raise PublicHTTPError(
                HTTPFailure.HTTP_ERROR, status=response.status
            )
        if response.content_type in HTML_TYPES:
            raise ManifestError("expected_media_segment")
        if selected:
            end = selected.start + selected.length - 1
            actual, slash, total = response.headers.get(
                "Content-Range", ""
            ).partition("/")
            if (
                actual != f"bytes {selected.start}-{end}"
                or not slash
                or not (
                    total == "*"
                    or (
                        len(total) <= 19
                        and total.isascii()
                        and total.isdigit()
                        and int(total) > end
                    )
                )
                or (
                    response.content_length is not None
                    and response.content_length != selected.length
                )
            ):
                raise ManifestError("invalid_segment_range")
