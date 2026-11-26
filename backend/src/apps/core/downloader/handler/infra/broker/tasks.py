from papilio_tasks.apps.schedulers import Task

from src.apps.core.downloader.handler.domain.dtos.requests import (
    DownloadRecovery,
)

recover_jobs = Task[[DownloadRecovery], int](name="downloader.jobs.recover.v1")
