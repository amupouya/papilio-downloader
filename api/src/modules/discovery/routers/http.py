from uuid import UUID

from dishka.integrations.fastapi import FromDishka, inject
from fastapi import APIRouter, Depends, HTTPException, Path, Query

from downloader_contracts.search import (
    SearchQuery,
    SearchSelection,
    SearchView,
)
from src.config.security import authenticated
from src.modules.discovery.interfaces import IDiscovery

router = APIRouter(
    prefix="/internal/search", dependencies=[Depends(authenticated)]
)


@router.post("/{owner}", response_model=SearchView)
@inject
async def start(
    body: SearchQuery,
    discovery: FromDishka[IDiscovery],
    owner: int = Path(gt=0),
):
    try:
        result = await discovery.start(owner, body)
    except ValueError as error:
        raise HTTPException(503, str(error)) from None
    return result


@router.get("/{owner}/{id}", response_model=SearchView)
@inject
async def page(
    id: UUID,
    discovery: FromDishka[IDiscovery],
    owner: int = Path(gt=0),
    offset: int = Query(default=0, ge=-1, le=200),
):
    try:
        result = await discovery.page(owner, str(id), offset)
    except ValueError as error:
        raise HTTPException(400, str(error)) from None
    return result


@router.get("/{owner}/{id}/selection/{index}", response_model=SearchSelection)
@inject
async def select(
    id: UUID,
    discovery: FromDishka[IDiscovery],
    owner: int = Path(gt=0),
    index: int = Path(ge=0, lt=200),
):
    try:
        result = await discovery.select(owner, str(id), index)
    except ValueError as error:
        raise HTTPException(400, str(error)) from None
    return result
