"""Fenced, ordered collection sends with durable independent receipts."""

from datetime import datetime, timezone
from uuid import UUID, uuid5

from papilio.infra.db.tools.decorators import transactional

from downloader_contracts.api import DeliveryRequest
from src.modules.delivery.domain.collections import (
    CollectionEvidence,
    CollectionReceipts,
    ItemChange,
    ItemPlan,
    ItemRecord,
)
from src.modules.delivery.domain.evidence import DeliveryEvidence
from src.modules.delivery.interfaces import (
    ITelegramReferences,
    ItemData,
    ReceiptObserver,
    TelegramGateway,
)


class OrderedDelivery:
    def __init__(
        self,
        repository: ItemData,
        gateway: TelegramGateway,
        references: ITelegramReferences | None = None,
    ):
        self.references = references
        self.repository, self.gateway = repository, gateway

    @transactional
    async def prepare(self, requests: tuple[DeliveryRequest, ...]) -> None:
        if not 2 <= len(requests) <= 50:
            raise ValueError("invalid_collection")
        first = requests[0]
        if any(
            r.id != first.id
            or r.owner_id != first.owner_id
            or r.token != first.token
            or r.item_index != i
            or r.total_items != len(requests)
            for i, r in enumerate(requests)
        ):
            raise ValueError("invalid_collection")
        now = datetime.now(timezone.utc).replace(tzinfo=None)
        plans = tuple(
            ItemPlan(
                id=str(uuid5(UUID(str(r.id)), f"delivery:{r.item_index}")),
                job_id=str(r.id),
                owner_id=r.owner_id,
                artifact_token=str(r.token),
                item_index=i,
                total_items=len(requests),
                filename=r.filename,
                source_url=r.source_url,
                origin_url=r.origin_url,
                media=r.media.model_dump(mode="json") if r.media else None,
                bytes=r.bytes,
                created_at=now,
            )
            for i, r in enumerate(requests)
        )
        await self.repository.prepare(plans)
        rows = await self.repository.by_job(str(first.id), lock=True)
        if len(rows) != len(plans) or any(
            (
                row.owner_id,
                row.artifact_token,
                row.filename,
                row.bytes,
                row.item_index,
                row.source_url,
                row.origin_url,
                row.media,
            )
            != (
                plan.owner_id,
                plan.artifact_token,
                plan.filename,
                plan.bytes,
                plan.item_index,
                plan.source_url,
                plan.origin_url,
                plan.media,
            )
            for row, plan in zip(rows, plans, strict=True)
        ):
            raise ValueError("collection_delivery_conflict")

    @transactional
    async def claim(self, request: DeliveryRequest) -> tuple[ItemRecord, bool]:
        rows = await self.repository.by_job(str(request.id), lock=True)
        if request.item_index is None or request.item_index >= len(rows):
            raise ValueError("invalid_collection")
        row = rows[request.item_index]
        if row.owner_id != request.owner_id or row.artifact_token != str(
            request.token
        ):
            raise ValueError("collection_delivery_conflict")
        previous_sent = all(
            r.status == "sent" and r.receipt is not None and r.receipt > 0
            for r in rows[: request.item_index]
        )
        if row.status == "pending" and previous_sent:
            await self.repository.change(row.id, ItemChange(status="sending"))
            return row, True
        return row, False

    @transactional
    async def record(
        self, request: DeliveryRequest, evidence: DeliveryEvidence
    ) -> None:
        rows = await self.repository.by_job(str(request.id), lock=True)
        if request.item_index is None or request.item_index >= len(rows):
            raise ValueError("invalid_collection")
        row = rows[request.item_index]
        if row.owner_id != request.owner_id or row.artifact_token != str(
            request.token
        ):
            raise ValueError("collection_delivery_conflict")
        evidence = DeliveryEvidence.from_response(
            evidence.outcome, evidence.receipt
        )
        status = (
            "sent"
            if evidence.outcome == "sent"
            else "rejected"
            if evidence.outcome == "rejected"
            else "unknown"
        )
        if row.status == status and row.receipt == evidence.receipt:
            return
        if row.status != "sending":
            raise ValueError("collection_delivery_conflict")
        await self.repository.change(
            row.id, ItemChange(status=status, receipt=evidence.receipt)
        )

    @transactional
    async def confirmed(self, job: str) -> CollectionReceipts:
        rows = await self.repository.by_job(job)
        sent = tuple(
            r
            for r in rows
            if r.status == "sent" and r.receipt is not None and r.receipt > 0
        )
        return CollectionReceipts(
            len(sent),
            sum(r.bytes for r in sent),
            sent[-1].receipt if sent else None,
        )

    async def send_collection(
        self, requests: tuple[DeliveryRequest, ...], observe: ReceiptObserver
    ) -> CollectionEvidence:
        await self.prepare(requests)
        result = await self.send_next(requests, observe, 0)
        return result

    async def send_next(
        self,
        requests: tuple[DeliveryRequest, ...],
        observe: ReceiptObserver,
        index: int,
    ) -> CollectionEvidence:
        if index == len(requests):
            return CollectionEvidence(
                "sent", await self.confirmed(str(requests[0].id))
            )
        request = requests[index]
        row, claimed = await self.claim(request)
        if not claimed:
            if (
                row.status == "sent"
                and row.receipt is not None
                and row.receipt > 0
            ):
                result = await self.send_next(requests, observe, index + 1)
                return result
            outcome = "rejected" if row.status == "rejected" else "unknown"
            return CollectionEvidence(
                outcome, await self.confirmed(str(request.id))
            )
        response = await self.gateway.send(request)
        if self.references is not None:
            await self.references.remember(request, response)
        evidence = DeliveryEvidence.from_response(
            response.outcome, response.message_id
        )
        active = await observe(request, evidence)
        if evidence.outcome != "sent" or not active:
            outcome = evidence.outcome if active else "unknown"
            return CollectionEvidence(
                outcome, await self.confirmed(str(request.id))
            )
        result = await self.send_next(requests, observe, index + 1)
        return result
