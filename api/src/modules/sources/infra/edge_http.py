"""Loopback-only extraction transport with bounded concurrency."""

import asyncio
import base64
import secrets

from aiohttp import web

from downloader_contracts.engine import (
    ExtractedArtifact,
    ExtractedMember,
    ExtractionEvent,
    ExtractionRequest,
)
from src.config.settings import Runtime
from src.modules.sources.interfaces import IEdgeExtraction
from src.modules.storage.interfaces import ArtifactFiles


class EdgeGateway:
    def __init__(
        self,
        config: Runtime,
        files: ArtifactFiles,
        extraction: IEdgeExtraction,
    ):
        self.config, self.files, self.extraction = config, files, extraction
        self.capacity = asyncio.Lock()
        self.app = web.Application(client_max_size=2_000_000)
        self.app.add_routes(
            [
                web.post("/extract", self.extract),
                web.get("/health", self.health),
            ]
        )

    async def health(self, request):
        ready = self.extraction.ready()
        return web.json_response(
            {"ready": ready, "release": self.config.release},
            status=200 if ready else 503,
        )

    async def extract(self, request: web.Request):
        expected = self.config.service_key.get_secret_value()
        if not secrets.compare_digest(
            request.headers.get("X-Engine-Key", "").encode(
                "utf-8", errors="surrogatepass"
            ),
            expected.encode("utf-8"),
        ):
            raise web.HTTPUnauthorized()
        if self.capacity.locked():
            raise web.HTTPServiceUnavailable()
        try:
            command = ExtractionRequest.model_validate_json(
                await request.read()
            )
        except ValueError:
            raise web.HTTPBadRequest() from None
        if command.max_bytes != self.config.max_bytes:
            raise web.HTTPRequestEntityTooLarge(
                max_size=self.config.max_bytes, actual_size=command.max_bytes
            )
        if not self.extraction.ready():
            raise web.HTTPServiceUnavailable()
        async with self.capacity:
            response = web.StreamResponse(
                headers={"Content-Type": "application/octet-stream"}
            )
            await response.prepare(request)

            async def progress(snapshot):
                await response.write(
                    ExtractionEvent(kind="progress", progress=snapshot)
                    .model_dump_json()
                    .encode()
                    + b"\n"
                )
                return True

            try:
                file = await self.extraction.execute(command, progress)
                stem = f"{command.id}-{command.token}"
                path = self.config.artifact_root / f"{stem}.dat"
                checksum = await asyncio.to_thread(
                    path.with_suffix(".sha256").read_text
                )
                event = ExtractionEvent(
                    kind="artifact",
                    artifact=ExtractedArtifact(
                        bytes=file.bytes,
                        filename=file.filename,
                        sha256=checksum.strip(),
                        source_url=file.source_url,
                        media=file.media,
                        members=[
                            ExtractedMember(
                                archive_name=m.archive_name,
                                filename=m.filename,
                                bytes=m.bytes,
                                source_url=m.source_url,
                            )
                            for m in file.members
                        ],
                        cookies=base64.b64encode(
                            file.renewed_cookies.get_secret_value()
                        ).decode()
                        if file.renewed_cookies is not None
                        else None,
                    ),
                )
                await response.write(event.model_dump_json().encode() + b"\n")
                with path.open("rb") as media:
                    while chunk := await asyncio.to_thread(media.read, 65536):
                        await response.write(chunk)
                await response.write_eof()
            except (ConnectionError, asyncio.CancelledError):
                raise
            except (ValueError, OSError) as error:
                # No exception details or signed URLs go onto the wire.
                await response.write(
                    ExtractionEvent(
                        kind="error",
                        error=str(error)
                        if str(error)
                        in {
                            "too_large",
                            "login_required",
                            "source_unavailable",
                            "matching_track_unavailable",
                            "incomplete_catalogue",
                            "spotify_unavailable",
                            "unsupported_source",
                            "collection_unsupported",
                            "unsafe_url",
                            "incomplete_file",
                            "storage_full",
                        }
                        else "transfer_failed",
                    )
                    .model_dump_json()
                    .encode()
                    + b"\n"
                )
                await response.write_eof()
            finally:
                await asyncio.to_thread(
                    self.files.remove, str(command.id), str(command.token)
                )
            return response
