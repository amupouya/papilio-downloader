from pathlib import PurePosixPath

from aiohttp import ClientResponse

from src.apps.channels.ph.files.domain.results.sources import (
    FileSource,
    ManifestSource,
    PageSource,
    RemoteFile,
)
from src.shared.infra.http.errors import HTTPFailure, PublicHTTPError
from src.shared.infra.http.media import HTML_TYPES, manifest_format
from src.shared.infra.http.streams import body_chunks

_FILENAME_CONTROLS = dict.fromkeys([*range(32), 127])


class HTTPFileResponse:
    @staticmethod
    def source(response: ClientResponse, max_bytes: int) -> FileSource:
        """Describe the source from response headers."""
        if response.status == 403:
            result = PageSource(url=str(response.url))
        else:
            if response.status != 200:
                raise PublicHTTPError(
                    HTTPFailure.HTTP_ERROR, status=response.status
                )
            if response.content_type in HTML_TYPES:
                result = PageSource(url=str(response.url))
            else:
                kind = manifest_format(response.url, response.content_type)
                if kind is not None:
                    result = ManifestSource(url=str(response.url), format=kind)
                else:
                    result = RemoteFile(
                        filename=HTTPFileResponse.filename(response),
                        media_type=response.content_type,
                        size_bytes=response.content_length,
                        chunks=body_chunks(response, max_bytes=max_bytes),
                    )
        return result

    @staticmethod
    def filename(response: ClientResponse) -> str:
        """Keep a single filename component from the header or URL path."""
        disposition = response.content_disposition
        provided = disposition.filename if disposition else None
        path = (provided or response.url.path).replace("\\", "/")
        name = PurePosixPath(path).name.translate(_FILENAME_CONTROLS)
        return name if name and name != ".." else "download"
