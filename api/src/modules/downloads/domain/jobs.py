"""Guarded job lifecycle; persistence must enforce concurrent transitions."""

from dataclasses import dataclass
from uuid import UUID

from downloader_contracts.jobs import JobStatus

_TRANSITIONS: dict[JobStatus, frozenset[JobStatus]] = {
    JobStatus.ACCEPTED: frozenset(
        {
            JobStatus.PLANNING,
            JobStatus.CANCELLED,
            JobStatus.FAILED,
        }
    ),
    JobStatus.PLANNING: frozenset(
        {
            JobStatus.QUEUED,
            JobStatus.CANCELLED,
            JobStatus.FAILED,
        }
    ),
    JobStatus.QUEUED: frozenset(
        {
            JobStatus.DOWNLOADING,
            JobStatus.CANCELLED,
            JobStatus.FAILED,
        }
    ),
    JobStatus.DOWNLOADING: frozenset(
        {
            JobStatus.DELIVERING,
            JobStatus.CANCELLED,
            JobStatus.FAILED,
        }
    ),
    JobStatus.DELIVERING: frozenset(
        {
            JobStatus.COMPLETED,
            JobStatus.PARTIAL,
            JobStatus.FAILED,
            JobStatus.DELIVERY_UNKNOWN,
            JobStatus.CANCELLED,
        }
    ),
    # Unknown sends require reconciliation or an explicit owner decision.
    JobStatus.DELIVERY_UNKNOWN: frozenset(),
    JobStatus.COMPLETED: frozenset(),
    JobStatus.PARTIAL: frozenset(),
    JobStatus.FAILED: frozenset(),
    JobStatus.CANCELLED: frozenset(),
}


@dataclass(frozen=True, slots=True)
class DownloadJob:
    id: UUID
    owner_id: int
    status: JobStatus = JobStatus.ACCEPTED

    def __post_init__(self) -> None:
        if self.owner_id <= 0:
            raise ValueError("A job requires a positive Telegram user ID")
        if not isinstance(self.status, JobStatus):
            raise ValueError("A job requires a valid status")

    def transition(self, target: JobStatus) -> "DownloadJob":
        if target not in _TRANSITIONS[self.status]:
            raise ValueError(
                f"Invalid job transition: {self.status} -> {target}"
            )
        return DownloadJob(self.id, self.owner_id, target)
