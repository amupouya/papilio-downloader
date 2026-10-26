class TransferFailed(ValueError):
    """Stable transfer failure without private source details."""


class ExtractionRequired(TransferFailed):
    """Non-media response with a guarded effective URL; never log the URL."""

    def __init__(self, url: str):
        super().__init__("direct_link_required")
        self.resolved_url = url
