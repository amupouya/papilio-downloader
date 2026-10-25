from src.modules.sources.domain.catalogue import TrackCollection
from src.modules.sources.domain.collections import spotify_collection
from src.modules.sources.domain.media import input_container
from src.modules.sources.domain.platforms import source_platform
from src.modules.sources.domain.sharing import public_candidate
from src.modules.sources.infra.direct import PublicResolver
from src.modules.sources.infra.network import install_public_network

__all__ = [
    "media_options",
    "canonical_download_url",
    "TrackCollection",
    "source_platform",
    "public_candidate",
    "spotify_collection",
    "input_container",
    "install_public_network",
    "PublicResolver",
]

from src.modules.sources.domain.identities import (
    canonical_download_url as canonical_download_url,
)
from src.modules.sources.domain.profiles import media_options as media_options
from src.modules.sources.domain.search import (
    search_download_url as search_download_url,
)
