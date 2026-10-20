from papilio.infra.db.table import BaseTable
from sqlalchemy import Index, UniqueConstraint

from src.modules.recognition.domain.models import RecognitionModel


class RecognitionTable(RecognitionModel, BaseTable, table=True):
    __table_args__ = (
        UniqueConstraint(
            "owner_id", "request_key", name="uq_recognition_request"
        ),
        Index("ix_recognition_owner_status", "owner_id", "status"),
    )
