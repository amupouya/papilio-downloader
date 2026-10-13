import httpx

from src.config.settings import Runtime


class TelegramLedgerRecovery:
    """Trigger gateway reconciliation using Telegram payment evidence."""

    def __init__(self, config: Runtime):
        self.config = config

    async def recover(self) -> None:
        async with httpx.AsyncClient(
            base_url=self.config.gateway_url,
            headers={
                "X-Service-Key": self.config.service_key.get_secret_value()
            },
            timeout=httpx.Timeout(25, connect=5),
            trust_env=False,
        ) as client:
            response = await client.post("/internal/stars/reconcile")
            response.raise_for_status()
