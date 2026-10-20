import httpx

from downloader_contracts.api import (
    DeliveryRequest,
    DeliveryResult,
    Notice,
    ProgressNotice,
)
from downloader_contracts.music import RecognitionNotice
from src.config.settings import Runtime


class Gateway:
    def __init__(self, config: Runtime):
        self.config = config

    async def recognition_result(self, notice: RecognitionNotice) -> None:
        try:
            async with self.client() as client:
                await client.post(
                    "/internal/recognition",
                    json=notice.model_dump(mode="json"),
                    timeout=8,
                )
        except httpx.HTTPError:
            return

    async def progress(self, request: ProgressNotice) -> None:
        try:
            async with self.client() as client:
                await client.post(
                    "/internal/progress",
                    json=request.model_dump(mode="json"),
                    timeout=6,
                )
        except (httpx.HTTPError, ValueError):
            return

    def client(self):
        return httpx.AsyncClient(
            base_url=self.config.gateway_url,
            headers={
                "X-Service-Key": self.config.service_key.get_secret_value()
            },
            timeout=httpx.Timeout(self.config.delivery_seconds, connect=5),
            trust_env=False,
        )

    async def send(self, request: DeliveryRequest) -> DeliveryResult:
        try:
            async with self.client() as client:
                response = await client.post(
                    "/internal/deliver", json=request.model_dump(mode="json")
                )
                response.raise_for_status()
                result = DeliveryResult.model_validate(response.json())
                return result
        except (httpx.HTTPError, ValueError):
            return DeliveryResult(outcome="unknown")

    async def notice(self, request: Notice) -> None:
        try:
            async with self.client() as client:
                await client.post(
                    "/internal/notice",
                    json=request.model_dump(mode="json"),
                )
        except httpx.HTTPError:
            return
