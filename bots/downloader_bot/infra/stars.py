from dataclasses import dataclass

from aiogram import Bot
from aiogram.types import TransactionPartnerUser

from downloader_contracts.tips import TipReceipt, TipRefund


@dataclass(frozen=True)
class LedgerPage:
    count: int
    receipts: tuple[TipReceipt | TipRefund, ...]


class TelegramStarLedger:
    def __init__(self, bot: Bot):
        self.bot = bot

    async def page(self, offset: int) -> LedgerPage:
        result = await self.bot.get_star_transactions(offset=offset, limit=100)
        receipts: list[TipReceipt | TipRefund] = []
        for transaction in result.transactions:
            partner = transaction.source or transaction.receiver
            if (
                not isinstance(partner, TransactionPartnerUser)
                or partner.transaction_type != "invoice_payment"
            ):
                continue
            if transaction.nanostar_amount or not transaction.amount:
                raise ValueError("Unexpected fractional invoice receipt")
            if (
                transaction.receiver is not None
                and not partner.invoice_payload
            ):
                # Refunds may omit payload; retain charge evidence even if the
                # corresponding incoming transaction is encountered later.
                if abs(transaction.amount) <= 10000:
                    receipts.append(
                        TipRefund(
                            owner_id=partner.user.id,
                            amount=abs(transaction.amount),
                            charge_id=transaction.id,
                        )
                    )
                continue
            if not (partner.invoice_payload or "").startswith("tip:v1:"):
                continue
            receipts.append(
                TipReceipt(
                    owner_id=partner.user.id,
                    payload=partner.invoice_payload or "",
                    amount=abs(transaction.amount),
                    currency="XTR",
                    charge_id=transaction.id,
                    refunded=transaction.receiver is not None,
                )
            )
        return LedgerPage(len(result.transactions), tuple(receipts))
