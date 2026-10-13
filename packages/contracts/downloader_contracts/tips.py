from typing import Literal
from uuid import UUID

from pydantic import BaseModel, Field


class TipCreate(BaseModel):
    request_key: str = Field(min_length=1, max_length=100)
    amount: int = Field(ge=1, le=10000)
    terms: Literal["voluntary-v1"]


class TipView(BaseModel):
    id: UUID
    owner_id: int
    amount: int
    state: Literal["pending", "checkout", "paid", "refunded"]


class TipCheck(BaseModel):
    owner_id: int = Field(gt=0)
    payload: str = Field(max_length=128)
    amount: int = Field(gt=0)
    currency: Literal["XTR"]


class TipCheckout(TipCheck):
    query_id: str = Field(min_length=1, max_length=128)


class TipReceipt(TipCheck):
    charge_id: str = Field(min_length=1, max_length=255)
    refunded: bool = False


class TipSupport(BaseModel):
    text: str = Field(min_length=1, max_length=2000)


class TipRefund(BaseModel):
    owner_id: int = Field(gt=0)
    amount: int = Field(ge=1, le=10000)
    charge_id: str = Field(min_length=1, max_length=255)


class TipScanAdvance(BaseModel):
    expected: int = Field(ge=0)
    offset: int = Field(ge=0)
