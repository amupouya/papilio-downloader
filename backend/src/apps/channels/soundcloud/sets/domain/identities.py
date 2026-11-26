from src.apps.channels.soundcloud.tracks.domain.identities import check_slug


def check_set_identity(artist: str, slug: str) -> None:
    check_slug(artist)
    check_slug(slug)
