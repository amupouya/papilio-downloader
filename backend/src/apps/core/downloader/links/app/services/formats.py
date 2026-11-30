from src.apps.core.downloader.links.app.interfaces.links import (
    ILinkInspectionService,
)
from src.apps.core.downloader.links.domain.formats import FormatChoices
from src.apps.core.downloader.links.domain.results.formats import FormatOffer


class FormatOptions:
    def __init__(self, links: ILinkInspectionService) -> None:
        self.links = links

    def for_text(self, text: str) -> FormatOffer | None:
        """Return choices from the local classification of one link."""
        result = None
        matches = self.links.scan(text)
        if len(matches) == 1 and (target := matches[0].target) is not None:
            choices = FormatChoices.for_target(target)
            if len(choices) > 1:
                result = FormatOffer(target.url, choices)
        return result
