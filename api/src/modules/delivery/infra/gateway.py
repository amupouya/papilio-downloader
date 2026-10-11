import httpx

from downloader_contracts.api import DeliveryRequest, DeliveryResult
from src.config.settings import Runtime
from src.modules.downloads.domain.records import JobRecord


class Gateway:
    def __init__(self, config: Runtime):
        self.config = config

    def client(self):
        return httpx.AsyncClient(
            base_url=self.config.gateway_url,
            headers={
                "X-Service-Key": self.config.service_key.get_secret_value()
            },
            timeout=httpx.Timeout(130, connect=5),
            trust_env=False,
        )

    async def send(self, job: JobRecord) -> tuple[str, int | None]:
        if not job.token:
            raise ValueError("Missing delivery token")
        body = DeliveryRequest.model_validate(
            {
                "id": job.id,
                "token": job.token,
                "owner_id": job.owner_id,
                "filename": job.filename,
                "bytes": job.bytes,
            }
        )
        try:
            async with self.client() as client:
                response = await client.post(
                    "/internal/deliver", json=body.model_dump(mode="json")
                )
                response.raise_for_status()
                result = DeliveryResult.model_validate(response.json())
                return result.outcome, result.message_id
        except (httpx.HTTPError, ValueError):
            return "unknown", None

    async def notice(self, owner_id: int, error: str) -> None:
        try:
            async with self.client() as client:
                await client.post(
                    "/internal/notice",
                    json={"owner_id": owner_id, "error": error},
                )
        except httpx.HTTPError:
            return
