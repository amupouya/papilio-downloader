from urllib.parse import urlsplit

from src.shared.infra.spotify.schemas import Artwork


def cover(images: tuple[Artwork, ...]) -> str | None:
    selected = None
    for item in sorted(images, key=lambda row: row.width or 0, reverse=True):
        target = urlsplit(item.url)
        if (
            target.scheme == "https"
            and target.hostname
            in {
                "i.scdn.co",
                "image-cdn-ak.spotifycdn.com",
                "image-cdn-fa.spotifycdn.com",
            }
            and target.port in {None, 443}
            and target.username is None
        ):
            selected = item.url
            break
    return selected
