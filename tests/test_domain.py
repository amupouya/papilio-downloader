"""Initial policy checks; these do not verify download or payment runtimes."""

import unittest
from uuid import uuid4

from downloader_contracts.jobs import JobStatus
from src.modules.billing.domain.plans import PlanCode, quota_bytes
from src.modules.downloads.domain.jobs import DownloadJob


class DownloadLifecycleTests(unittest.TestCase):
    def test_success_requires_download_and_delivery(self):
        job = DownloadJob(uuid4(), 123)
        with self.assertRaises(ValueError):
            job.transition(JobStatus.COMPLETED)
        for target in (
            JobStatus.PLANNING,
            JobStatus.QUEUED,
            JobStatus.DOWNLOADING,
            JobStatus.DELIVERING,
            JobStatus.COMPLETED,
        ):
            job = job.transition(target)
        self.assertEqual(job.status, JobStatus.COMPLETED)

    def test_unknown_delivery_cannot_be_automatically_retried(self):
        job = DownloadJob(uuid4(), 123, JobStatus.DELIVERY_UNKNOWN)
        for target in (JobStatus.DELIVERING, JobStatus.COMPLETED):
            with self.assertRaises(ValueError):
                job.transition(target)

    def test_cancelled_job_cannot_resume_or_complete(self):
        job = DownloadJob(uuid4(), 123).transition(JobStatus.CANCELLED)
        with self.assertRaises(ValueError):
            job.transition(JobStatus.DOWNLOADING)
        with self.assertRaises(ValueError):
            job.transition(JobStatus.COMPLETED)

    def test_invalid_owner_is_rejected(self):
        for owner in (0, -1):
            with self.assertRaises(ValueError):
                DownloadJob(uuid4(), owner)


class PlanPolicyTests(unittest.TestCase):
    def test_quotas_use_decimal_bytes(self):
        self.assertEqual(quota_bytes(PlanCode.FREE), 5_000_000_000)
        self.assertEqual(quota_bytes(PlanCode.PRO), 20_000_000_000)
        self.assertEqual(quota_bytes(PlanCode.PLUS), 50_000_000_000)
        self.assertEqual(quota_bytes(PlanCode.VIP), 100_000_000_000)

    def test_unknown_plan_is_rejected(self):
        with self.assertRaises(ValueError):
            quota_bytes("unconfigured")  # type: ignore[arg-type]
