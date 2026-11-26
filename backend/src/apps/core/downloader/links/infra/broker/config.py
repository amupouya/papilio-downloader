from faststream.nats import JStream


class BrokerConfig:
    resolved_subject = "downloader.links.resolved.v1"
    stream = JStream(
        "PAPILIO_DOWNLOADER_LINKS",
        subjects=[resolved_subject],
    )
