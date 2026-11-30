from faststream.nats import JStream
from nats.js.api import RetentionPolicy


class BrokerConfig:
    ready_subject = "downloader.jobs.ready.v1"
    publish_timeout = 0.25
    durable = "download-storage"
    stream = JStream(
        "PAPILIO_DOWNLOAD_JOBS",
        subjects=[ready_subject],
        retention=RetentionPolicy.WORK_QUEUE,
    )
    recovery_schedule = [
        {
            "schedule_id": "download-job-recovery",
            "interval": 60,
            "kwargs": {"query": {"older_than_seconds": 3600, "limit": 1000}},
        },
    ]
