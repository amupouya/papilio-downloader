from dataclasses import dataclass, field

from src.shared.enums.manifests import ManifestFormat


@dataclass(frozen=True, slots=True)
class PageMedia:
    url: str = field(repr=False)
    media_type: str | None
    manifest_format: ManifestFormat | None
