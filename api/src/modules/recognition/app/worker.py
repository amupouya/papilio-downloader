import asyncio

from papilio.infra.db.tools.decorators import transactional

from downloader_contracts.music import RecognitionNotice
from src.config.settings import Runtime
from src.modules.downloads.interfaces import ICachedMedia
from src.modules.messaging.inbox.public import IInbox
from src.modules.recognition.app.views import recognition_view
from src.modules.recognition.domain.records import GROUP, RecognitionRejected
from src.modules.recognition.interfaces import (
    AudioRecognizer,
    RecognitionData,
    RecognitionNotices,
)
from src.modules.sources.interfaces import IMusicSources, ISourceTransfers
from src.modules.storage.interfaces import (
    IArtifactActivity,
    IArtifactCleanup,
    IArtifactInspection,
    IRecognitionInputs,
)


class RecognitionWorker:
    def __init__(
        self,
        data: RecognitionData,
        sources: ISourceTransfers,
        audio: AudioRecognizer,
        files: IArtifactInspection,
        cleanup: IArtifactCleanup,
        inbox: IInbox,
        config: Runtime,
        inputs: IRecognitionInputs,
        notices: RecognitionNotices,
        cache: ICachedMedia,
        catalogue: IMusicSources,
        activity: IArtifactActivity,
    ):
        self.data, self.sources, self.audio = data, sources, audio
        self.inputs = inputs
        self.notices = notices
        self.cache = cache
        self.catalogue = catalogue
        self.activity = activity
        self.files, self.cleanup, self.inbox, self.config = (
            files,
            cleanup,
            inbox,
            config,
        )

    @transactional
    async def _claim(self, id: str, token: str):
        if not await self.inbox.owns(id, GROUP, token):
            raise RecognitionRejected("stale_recognition_attempt")
        return await self.data.claim(id, token)

    @transactional
    async def _get(self, id: str):
        return await self.data.get(id)

    async def _notify(self, id: str):
        value = await self._get(id)
        if value is not None and value.status_message_id is not None:
            await self.notices.recognition_result(
                RecognitionNotice(
                    owner_id=value.owner_id,
                    message_id=value.status_message_id,
                    result=recognition_view(value),
                )
            )

    @transactional
    async def _finish(self, id, token, track, error, matches=()):
        if not await self.inbox.owns(id, GROUP, token):
            raise RecognitionRejected("stale_recognition_attempt")
        await self.data.finish(id, token, track, error, matches)

    async def process(self, id: str, token: str) -> None:
        value = await self._claim(id, token)
        if value is None:
            await self._notify(id)
            return
        track, error, matches = None, None, ()

        async def checkpoint(snapshot):
            await self.inbox.extend(
                id, GROUP, token, self.config.transfer_seconds + 60
            )
            return True

        try:
            async with (
                asyncio.timeout(self.config.transfer_seconds + 40),
                self.activity.hold(id, token),
            ):
                if value.input_kind == "sources":
                    matches = tuple(
                        await self.catalogue.search_music(value.input_value)
                    )
                    await self._finish(id, token, None, None, matches)
                    await self._notify(id)
                    return
                if value.input_kind == "upload":
                    path = await self.inputs.get(
                        value.owner_id, value.input_value
                    )
                else:
                    file = await self.cache.get_file(
                        value.owner_id,
                        id,
                        token,
                        value.input_value,
                        checkpoint,
                    )
                    if file is None:
                        file = await self.sources.download(
                            id, token, value.input_value, checkpoint
                        )
                    if file.members:
                        raise ValueError("recognition_single_file_required")
                    path = await self.files.verified_path(
                        id, token, file.bytes
                    )
                track = await self.audio.recognize(
                    path, path.with_suffix(".sha256")
                )
        except (ValueError, TimeoutError) as failure:
            known = {
                "too_large",
                "storage_full",
                "unsafe_url",
                "recognition_single_file_required",
                "recognition_unavailable",
                "music_source_unavailable",
                "incomplete_file",
            }
            error = (
                str(failure)
                if str(failure) in known
                else "recognition_unavailable"
            )
        finally:
            await self.cleanup.remove(id, token)
        await self._finish(id, token, track, error)
        if value.input_kind == "upload":
            await self.inputs.remove(value.owner_id, value.input_value)
        await self._notify(id)
