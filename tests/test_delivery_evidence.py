import pytest

from src.modules.delivery.domain.evidence import DeliveryEvidence


@pytest.mark.parametrize(
    "outcome,receipt,expected",
    [
        ("sent", 42, DeliveryEvidence("sent", 42)),
        ("sent", None, DeliveryEvidence("unknown")),
        ("sent", 0, DeliveryEvidence("unknown")),
        ("sent", -1, DeliveryEvidence("unknown")),
        ("unknown", 42, DeliveryEvidence("unknown")),
        ("rejected", 42, DeliveryEvidence("rejected")),
    ],
)
def test_only_a_positive_send_receipt_establishes_delivery(
    outcome, receipt, expected
):
    assert DeliveryEvidence.from_response(outcome, receipt) == expected
