from src.modules.sources.domain.formats import MediaFormat, choose_formats


class BudgetFormats:
    def __init__(
        self,
        limit: int,
        duration: float | None,
        *,
        audio_only: bool = False,
        require_video: bool = False,
        max_height: int = 480,
        prefer_quality: bool = False,
    ):
        self.limit, self.duration = limit, duration
        self.max_height = max_height
        self.prefer_quality = prefer_quality
        self.audio_only = audio_only
        self.require_video = require_video

    def __call__(self, context: dict):
        raw = [
            f
            for f in context["formats"]
            if not f.get("has_drm")
            and "preview" not in str(f.get("format_id", "")).lower()
        ]
        if self.audio_only:
            raw = [f for f in raw if f.get("acodec") != "none"]
            raw = [f for f in raw if f.get("vcodec") == "none"] or raw
        models = tuple(
            MediaFormat(
                id=str(f["format_id"]),
                budget_bytes=self._size(f),
                height=int(f.get("height") or 0),
                video=not self.audio_only
                and f.get("vcodec") != "none"
                and (f.get("vcodec") is not None or bool(f.get("height"))),
                audio=f.get("acodec") != "none"
                and (f.get("acodec") is not None or f.get("vcodec") is None),
                preference=index,
                audio_ready=str(f.get("acodec") or "").startswith(
                    ("mp4a", "aac")
                ),
                video_ready=str(f.get("vcodec") or "").startswith(
                    ("avc1", "h264")
                ),
            )
            for index, f in enumerate(raw)
        )
        if self.require_video and not any(f.video for f in models):
            raise ValueError("source_unavailable")
        ids = choose_formats(
            models, self.limit, self.max_height, self.prefer_quality
        )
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
