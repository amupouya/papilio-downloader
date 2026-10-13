from downloader_bot.interfaces import RemoteTips, StarLedger
from downloader_contracts.tips import (
    TipCheckout,
    TipCreate,
    TipReceipt,
    TipRefund,
    TipView,
)


class TipRequests:
    def __init__(self, remote: RemoteTips, ledger: StarLedger):
        self.remote, self.ledger = remote, ledger

    async def create(self, owner: int, key: str, amount: int) -> TipView:
        return await self.remote.tip_create(
            owner,
            TipCreate(request_key=key, amount=amount, terms="voluntary-v1"),
        )

    async def check(self, body: TipCheckout) -> None:
        await self.remote.tip_check(body)

    async def capture(self, body: TipReceipt) -> TipView:
        return await self.remote.tip_capture(body)

    async def support(self, owner: int, text: str) -> None:
        await self.remote.tip_support(owner, text)

    async def recover_page(self, offset: int) -> int:
        page = await self.ledger.page(offset)
        errors = []
        for receipt in page.receipts:
            try:
                if isinstance(receipt, TipRefund):
                    await self.remote.tip_refund(receipt)
                else:
                    await self.capture(receipt)
            except Exception as error:
                errors.append(error)
        if errors:
            raise errors[0]
        return offset + page.count if page.count == 100 else 0

    async def recover_once(self) -> None:
        offset = await self.remote.tip_scan_offset()
        next_offset = await self.recover_page(offset)
        await self.remote.tip_scan_advance(offset, next_offset)
