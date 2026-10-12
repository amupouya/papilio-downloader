from dishka.integrations.fastapi import FromDishka, inject
from fastapi import APIRouter, HTTPException

from src.config.settings import Runtime
from src.modules.ops.health.interfaces import IHealthQueries

router = APIRouter()


@router.get("/health")
@inject
async def live(settings: FromDishka[Runtime]):
    return {"status": "alive", "release": settings.release}


@router.get("/ready")
@inject
async def ready(
    status: FromDishka[IHealthQueries], settings: FromDishka[Runtime]
):
    if not await status.ready():
        raise HTTPException(503, "dependencies_unavailable")
    return {"status": "ready", "release": settings.release}
