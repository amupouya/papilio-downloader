from dishka.integrations.fastapi import FromDishka, inject
from fastapi import APIRouter, Depends, HTTPException, Path

from downloader_contracts.tips import (
    TipCheckout,
    TipCreate,
    TipReceipt,
    TipRefund,
    TipScanAdvance,
    TipSupport,
    TipView,
)
from src.config.security import authenticated
from src.modules.billing.app.tips import TipCommands
from src.modules.billing.domain.tips import TipRejected

router = APIRouter(
    prefix="/internal/tips", dependencies=[Depends(authenticated)]
)


@router.post("/{owner}/orders", response_model=TipView)
@inject
async def create(
    body: TipCreate, tips: FromDishka[TipCommands], owner: int = Path(gt=0)
):
    try:
        return await tips.create(owner, body)
    except TipRejected as error:
        raise HTTPException(409, str(error)) from None


@router.post("/check")
@inject
async def check(body: TipCheckout, tips: FromDishka[TipCommands]):
    try:
        await tips.check(body)
        return {"valid": True}
    except TipRejected as error:
        raise HTTPException(409, str(error)) from None


@router.post("/receipt", response_model=TipView)
@inject
async def receipt(body: TipReceipt, tips: FromDishka[TipCommands]):
    try:
        return await tips.capture(body)
    except TipRejected as error:
        raise HTTPException(409, str(error)) from None


@router.post("/{owner}/support")
@inject
async def support(
    body: TipSupport, tips: FromDishka[TipCommands], owner: int = Path(gt=0)
):
    await tips.request_support(owner, body.text)
    return {"recorded": True}


@router.post("/refund")
@inject
async def refund(body: TipRefund, tips: FromDishka[TipCommands]):
    try:
        await tips.refund(body)
        return {"recorded": True}
    except TipRejected as error:
        raise HTTPException(409, str(error)) from None


@router.get("/scan")
@inject
async def scan(tips: FromDishka[TipCommands]):
    return {"offset": await tips.scan_offset()}


@router.post("/scan")
@inject
async def advance(body: TipScanAdvance, tips: FromDishka[TipCommands]):
    await tips.advance_scan(body.expected, body.offset)
    return {"recorded": True}
