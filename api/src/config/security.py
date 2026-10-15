import secrets

from dishka.integrations.fastapi import FromDishka, inject
from fastapi import Header, HTTPException

from src.config.settings import Runtime


@inject
async def authenticated(
    settings: FromDishka[Runtime],
    x_service_key: str = Header(default=""),
) -> None:
    if not secrets.compare_digest(
        x_service_key.encode("utf-8", errors="surrogatepass"),
        settings.service_key.get_secret_value().encode("utf-8"),
    ):
        raise HTTPException(401, "unauthorized")
