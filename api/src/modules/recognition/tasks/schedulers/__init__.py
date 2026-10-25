from papilio_tasks.apps.schedulers.backends.rabbit import (
    RabbitQueue,
    RabbitScheduler,
)

from src.modules.messaging.inbox.public import (
    IInbox,
    consume,
    current_attempt_token,
)
from src.modules.messaging.outbox.public import IOutbox
from src.modules.recognition.app.worker import RecognitionWorker
from src.modules.recognition.domain.records import GROUP, KIND


class RecognizeAudioTask(RabbitScheduler):
    queue = RabbitQueue(name="transfer")

    def __init__(
        self, inbox: IInbox, outbox: IOutbox, worker: RecognitionWorker
    ):
        self.inbox, self.outbox, self.worker = inbox, outbox, worker

    @consume(GROUP)
    async def run(self, id: str) -> None:
        message = await self.outbox.get(id)
        if (
            message is None
            or message.kind != KIND
            or message.aggregate_id != id
        ):
            raise ValueError("invalid_recognition_message")
        token = current_attempt_token()
        if token is None:
            raise RuntimeError("missing_recognition_attempt")
        await self.worker.process(id, token)
