from types import SimpleNamespace
from uuid import uuid4

import pytest
from aiogram.types import StarTransactions

from downloader_bot.app.tips import TipRequests
from downloader_bot.infra.stars import LedgerPage, TelegramStarLedger
from downloader_bot.routers.tips import TipUpdates
from downloader_contracts.tips import TipReceipt


def transaction(*, refunded=False, payload=None):
    partner = dict(
        type="user",
        transaction_type="invoice_payment",
        user=dict(id=123, is_bot=False, first_name="Test"),
        invoice_payload=payload or f"tip:v1:{uuid4()}",
    )
    return dict(
        id="charge",
        amount=-7 if refunded else 7,
        date=1800000000,
        **{"receiver" if refunded else "source": partner},
    )


async def test_star_adapter_preserves_refunds_and_skips_foreign_invoices():
    class Bot:
        async def get_star_transactions(self, **kwargs):
            assert kwargs == dict(offset=100, limit=100)
            return StarTransactions.model_validate(
                dict(
                    transactions=[
                        transaction(),
                        transaction(refunded=True),
                        transaction(payload="legacy-invoice"),
                    ]
                )
            )

    page = await TelegramStarLedger(Bot()).page(100)
    assert page.count == 3 and len(page.receipts) == 2
    assert not page.receipts[0].refunded and page.receipts[1].refunded
    assert page.receipts[1].amount == 7


async def test_recovery_replays_failed_page_without_advancing_cursor():
    receipt = TipReceipt(
        owner_id=123,
        payload=f"tip:v1:{uuid4()}",
        amount=7,
        currency="XTR",
        charge_id="charge",
    )

    class Remote:
        count = 0

        async def tip_capture(self, body):
            self.count += 1
            if self.count == 1:
                raise ConnectionError

    class Ledger:
        async def page(self, offset):
            assert offset == 100
            return LedgerPage(1, (receipt,))

    remote = Remote()
    app = TipRequests(remote, Ledger())
    with pytest.raises(ConnectionError):
        await app.recover_page(100)
    assert await app.recover_page(100) == 0
    assert remote.count == 2


async def test_checkout_rejects_disabled_and_wrong_currency():
    class Requests:
        async def check(self, body):
            raise AssertionError("Must not authorize")

    answers = []

    async def answer(**kwargs):
        answers.append(kwargs)

    query = SimpleNamespace(currency="USD", answer=answer)
    await TipUpdates(Requests(), False).checkout(query)
    await TipUpdates(Requests(), True).checkout(query)
    assert all(not answer["ok"] for answer in answers)


async def test_star_adapter_retains_payloadless_refund():
    from downloader_contracts.tips import TipRefund

    row = transaction(refunded=True)
    row["receiver"].pop("invoice_payload")

    class Bot:
        async def get_star_transactions(self, **kwargs):
            return StarTransactions.model_validate(dict(transactions=[row]))

    page = await TelegramStarLedger(Bot()).page(0)
    assert isinstance(page.receipts[0], TipRefund)
    assert page.receipts[0].charge_id == "charge"


async def test_reconcile_uses_remote_durable_cursor_after_restart():
    class Remote:
        async def tip_scan_offset(self):
            return 200

        async def tip_scan_advance(self, expected, offset):
            assert expected == 200 and offset == 0

    class Ledger:
        async def page(self, offset):
            assert offset == 200
            return LedgerPage(0, ())

    await TipRequests(Remote(), Ledger()).recover_once()


async def test_gateway_reconcile_is_authenticated_and_reports_failure():
    from aiohttp.test_utils import TestClient, TestServer
    from pydantic import SecretStr

    from downloader_bot.config.settings import BotSettings
    from downloader_bot.gateway import Gateway

    class Stars:
        calls = 0

        async def recover_once(self):
            self.calls += 1
            raise ConnectionError

    stars = Stars()
    settings = BotSettings(
        token=SecretStr("test-only"), service_key=SecretStr("x" * 32)
    )
    gateway = Gateway(None, None, settings, None, stars)
    async with TestClient(TestServer(gateway.app)) as client:
        assert (await client.post("/internal/stars/reconcile")).status == 401
        response = await client.post(
            "/internal/stars/reconcile", headers={"X-Service-Key": "x" * 32}
        )
        assert response.status == 503 and stars.calls == 1
