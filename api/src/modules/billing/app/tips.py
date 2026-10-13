from datetime import datetime, timedelta, timezone
from uuid import UUID, uuid4

from papilio.infra.db.tools.decorators import transactional

from downloader_contracts.tips import (
    TipCheck,
    TipCheckout,
    TipCreate,
    TipReceipt,
    TipRefund,
    TipView,
)
from src.modules.billing.domain.tips import (
    PaymentSupportModel,
    TipModel,
    TipRefundModel,
    TipRejected,
)
from src.modules.billing.interfaces import PaymentSupport, TipRefunds, Tips


def now() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


def view(row: TipModel) -> TipView:
    return TipView.model_validate(
        {
            "id": row.id,
            "owner_id": row.owner_id,
            "amount": row.amount,
            "state": row.state,
        }
    )


class TipCommands:
    def __init__(
        self, tips: Tips, support: PaymentSupport, refunds: TipRefunds
    ):
        self.tips, self.support, self.refunds = tips, support, refunds

    @transactional
    async def create(self, owner: int, body: TipCreate) -> TipView:
        await self.tips.gate()
        existing = await self.tips.by_key(owner, body.request_key)
        if existing is not None:
            if existing.amount != body.amount or existing.terms != body.terms:
                raise TipRejected("idempotency_conflict")
            return view(existing)
        row = await self.tips.create(
            TipModel(
                id=str(uuid4()),
                owner_id=owner,
                request_key=body.request_key,
                amount=body.amount,
                terms=body.terms,
                created_at=now(),
            )
        )
        return view(row)

    async def _checked(self, body: TipCheck) -> TipModel:
        try:
            prefix, version, id = body.payload.split(":")
            if (prefix, version) != ("tip", "v1"):
                raise ValueError
            id = str(UUID(id))
        except ValueError:
            raise TipRejected("tip_not_found") from None
        row = await self.tips.get(id)
        if row is None or row.owner_id != body.owner_id:
            raise TipRejected("tip_not_found")
        if row.amount != body.amount or body.currency != "XTR":
            raise TipRejected("tip_amount_mismatch")
        return row

    @transactional
    async def check(self, body: TipCheckout) -> None:
        row = await self._checked(body)
        if row.state == "checkout" and row.checkout_id == body.query_id:
            return
        if row.state != "pending" or now() - row.created_at > timedelta(
            hours=24
        ):
            raise TipRejected("tip_expired")
        await self.tips.authorize(row.id, body.query_id)

    @transactional
    async def capture(self, body: TipReceipt) -> TipView:
        await self.tips.gate()
        row = await self._checked(body)
        other = await self.tips.charge(body.charge_id)
        if (other is not None and other.id != row.id) or (
            row.charge_id is not None and row.charge_id != body.charge_id
        ):
            raise TipRejected("tip_charge_conflict")
        evidence = await self.refunds.get(body.charge_id)
        if evidence is not None and (
            evidence.owner_id != body.owner_id
            or evidence.amount != body.amount
        ):
            raise TipRejected("tip_refund_conflict")
        refunded = row.refunded or body.refunded or evidence is not None
        await self.tips.receipt(row.id, body.charge_id, refunded)
        return TipView(
            id=UUID(row.id),
            owner_id=row.owner_id,
            amount=row.amount,
            state="refunded" if refunded else "paid",
        )

    @transactional
    async def request_support(self, owner: int, text: str) -> None:
        await self.support.create(
            PaymentSupportModel(
                id=str(uuid4()), owner_id=owner, text=text, created_at=now()
            )
        )

    @transactional
    async def refund(self, body: TipRefund) -> None:
        await self.tips.gate()
        existing = await self.refunds.get(body.charge_id)
        if existing is not None:
            if (
                existing.owner_id != body.owner_id
                or existing.amount != body.amount
            ):
                raise TipRejected("tip_refund_conflict")
        else:
            await self.refunds.create(
                TipRefundModel(
                    charge_id=body.charge_id,
                    owner_id=body.owner_id,
                    amount=body.amount,
                )
            )
        order = await self.tips.charge(body.charge_id)
        if order is not None:
            if order.owner_id != body.owner_id or order.amount != body.amount:
                raise TipRejected("tip_refund_conflict")
            await self.tips.receipt(order.id, body.charge_id, True)

    @transactional
    async def support_page(self, offset: int) -> list[dict]:
        if offset < 0:
            raise ValueError("Invalid offset")
        return [row.model_dump() for row in await self.support.page(offset)]

    @transactional
    async def scan_offset(self) -> int:
        await self.tips.gate()
        return await self.tips.offset()

    @transactional
    async def advance_scan(self, expected: int, offset: int) -> None:
        await self.tips.gate()
        await self.tips.advance(expected, offset)
