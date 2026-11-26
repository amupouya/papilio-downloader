from collections.abc import Mapping


class ProviderFacts:
    _texts = (
        "description",
        "uploader",
        "uploader_id",
        "channel",
        "album",
        "upload_date",
        "release_date",
        "language",
        "license",
        "availability",
    )
    _counts = (
        "width",
        "height",
        "view_count",
        "like_count",
        "dislike_count",
        "comment_count",
        "repost_count",
        "share_count",
        "save_count",
        "download_count",
    )

    @classmethod
    def select(cls, source: Mapping[str, object]) -> dict[str, object]:
        """Project bounded public facts and never copy raw source options."""
        facts: dict[str, object] = {}
        if isinstance(
            identity := source.get("id"), (str, int)
        ) and not isinstance(identity, bool):
            facts["id"] = str(identity)[:128]
        for name in cls._texts:
            if isinstance(value := source.get(name), str):
                facts[name] = value[: 12000 if name == "description" else 512]
        for name in cls._counts:
            if (
                type(value := source.get(name)) is int
                and 0 <= value <= 2**63 - 1
            ):
                facts[name] = value
        for name in ("tags", "categories", "artists"):
            if isinstance(items := source.get(name), (list, tuple)):
                facts[name] = [
                    item[:120] for item in items[:30] if isinstance(item, str)
                ]
        return facts
