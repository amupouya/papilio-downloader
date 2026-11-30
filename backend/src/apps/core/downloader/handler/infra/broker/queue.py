from asyncio import gather

from anyio import move_on_after
from faststream.exceptions import IncorrectState
from faststream.nats import NatsBroker
from nats.errors import Error as NatsError
from papilio_tasks.apps.events.publishers.nats import publisher

from src.apps.core.downloader.handler.domain.models.events import DownloadReady
from src.apps.core.downloader.handler.infra.broker.config import BrokerConfig

direct_download_ready = publisher(
    DownloadReady,
    subject=BrokerConfig.ready_subject,
    name="download_ready_direct",
)


class NatsDownloadQueue:
    def __init__(self, broker: NatsBroker | None) -> None:
        self.broker = broker

    async def publish(self, ids: tuple[int, ...]) -> tuple[int, ...]:
        """Send one bounded set without waiting for broker or consumer ACK.

        Args:
            ids: Committed job identities from a single admission.
        Returns:
            Identities rejected locally by the publisher.
        """
        rejected: tuple[int, ...] = ids
        broker = self.broker
        if broker is not None:
            if len(ids) == 1:
                rejected = () if await self._send(broker, ids[0]) else ids
            else:
                accepted = await gather(
                    *(self._send(broker, id) for id in ids)
                )
                rejected = tuple(
                    id
                    for id, sent in zip(ids, accepted, strict=True)
                    if not sent
                )
        return rejected

    @staticmethod
    async def _send(broker: NatsBroker, id: int) -> bool:
        sent = False
        try:
            if broker.connection.is_connected:
                # The existing JetStream captures this subject without a reply.
                with move_on_after(BrokerConfig.publish_timeout) as timeout:
                    await direct_download_ready.publish(
                        DownloadReady(download_id=id)
                    )
                sent = not timeout.cancel_called
        except (IncorrectState, NatsError):
            pass
        return sent
