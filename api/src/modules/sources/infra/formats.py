from src.modules.sources.domain.formats import MediaFormat, choose_formats


class BudgetFormats:
    def __init__(self, limit: int, duration: float | None):
        self.limit, self.duration = limit, duration

    def __call__(self, context: dict):
        raw = [f for f in context["formats"] if not f.get("has_drm")]
        models = tuple(
            MediaFormat(
                id=str(f["format_id"]),
                budget_bytes=self._size(f),
                height=int(f.get("height") or 0),
                video=f.get("vcodec") != "none"
                and (f.get("vcodec") is not None or bool(f.get("height"))),
                audio=f.get("acodec") != "none"
                and (f.get("acodec") is not None or f.get("vcodec") is None),
                preference=index,
            )
            for index, f in enumerate(raw)
        )
        ids = choose_formats(models, self.limit)
        selected = [
            next(f for f in raw if str(f["format_id"]) == id) for id in ids
        ]
        if len(selected) == 1:
            return iter(selected)
        video, audio = selected
        return iter(
            [
                {
                    "format_id": "+".join(ids),
                    "ext": video["ext"],
                    "requested_formats": selected,
                    "protocol": video["protocol"] + "+" + audio["protocol"],
                    "vcodec": video["vcodec"],
                    "acodec": audio["acodec"],
                    "height": video.get("height"),
                }
            ]
        )

    def _size(self, info: dict) -> int | None:
        if size := info.get("filesize") or info.get("filesize_approx"):
            return int(size)
        if self.duration and info.get("tbr"):
            return int(self.duration * info["tbr"] * 1000 / 8)
        return None
