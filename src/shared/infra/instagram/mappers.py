from json import JSONDecoder
from re import compile

from src.shared.infra.gallerydl.instagram import INSTAGRAM_MEDIA_HOSTS
from src.shared.infra.instagram.schemas import EmbedContext, EmbedPost
from src.shared.infra.media.mappers import MediaSourceMapper
from src.shared.media.errors import MediaSourceError
from src.shared.media.results import MediaCollection


class InstagramEmbedMapper:
    _context = compile(r'"contextJSON"\s*:\s*')

    @classmethod
    def collection(cls, body: bytes, code: str) -> MediaCollection | None:
        """Read a complete ordered collection from the matching embed."""
        post = cls.read_post(body)
        return cls.map_post(post, code) if post is not None else None

    @classmethod
    def read_post(cls, body: bytes) -> EmbedPost | None:
        """Read the provider's typed post or report an absent embed."""
        post = None
        try:
            text = body.decode("utf-8")
            if entry := cls._context.search(text):
                raw, _ = JSONDecoder().raw_decode(text, entry.end())
                if raw is not None:
                    data = EmbedContext.model_validate_json(raw)
                    post = data.gql_data.shortcode_media
        except (ValueError, RecursionError):
            raise MediaSourceError("incomplete_instagram_embed") from None
        return post

    @staticmethod
    def map_post(post: EmbedPost, code: str) -> MediaCollection:
        """Map original media and post metadata in display order."""
        if post.shortcode != code:
            raise MediaSourceError("instagram_embed_identity_mismatch")
        if post.typename == "GraphSidecar":
            if post.edge_sidecar_to_children is None:
                raise MediaSourceError("incomplete_instagram_embed")
            nodes = tuple(
                edge.node for edge in post.edge_sidecar_to_children.edges
            )
        else:
            nodes = (post,)
        items = []
        for index, node in enumerate(nodes, 1):
            url = node.video_url if node.is_video else node.display_url
            if not url:
                raise MediaSourceError("incomplete_instagram_embed")
            items.append(
                {
                    "url": url,
                    "ext": "mp4" if node.is_video else "jpg",
                    "id": node.id or f"{code}-{index}",
                    "description": post.caption,
                    "uploader": post.author,
                    "like_count": post.likes,
                    "comment_count": post.comments,
                    "view_count": post.video_view_count,
                    "duration": node.video_duration,
                    "width": node.dimensions.width
                    if node.dimensions
                    else None,
                    "height": node.dimensions.height
                    if node.dimensions
                    else None,
                    "thumbnail": node.display_url if node.is_video else None,
                }
            )
        return MediaSourceMapper.collection(
            {"items": items}, hosts=INSTAGRAM_MEDIA_HOSTS
        )
