from src.shared.infra.gallerydl.schemas import GalleryRequest

INSTAGRAM_MEDIA_HOSTS = ("cdninstagram.com", "fbcdn.net", "instagram.com")


def instagram_request(path: str, *, subcategory: str) -> GalleryRequest:
    return GalleryRequest(
        url=f"https://www.instagram.com/{path}",
        category="instagram",
        subcategories=(subcategory,),
        hosts=INSTAGRAM_MEDIA_HOSTS,
    )
