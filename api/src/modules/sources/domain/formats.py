from dataclasses import dataclass


@dataclass(frozen=True)
class MediaFormat:
    id: str
    budget_bytes: int | None
    height: int
    video: bool
    audio: bool
    preference: int
    video_ready: bool = False
    audio_ready: bool = False


def choose_formats(
    formats: tuple[MediaFormat, ...],
    limit: int,
    max_height: int = 480,
    prefer_quality: bool = False,
) -> tuple[str, ...]:
    all_videos = [f for f in formats if f.video]
    videos = [f for f in all_videos if f.height <= max_height] or all_videos
    audio = [f for f in formats if f.audio and not f.video]
    plans: list[tuple[tuple[str, ...], int | None, int, int, bool, bool]] = []
    if videos:
        plans.extend(
            (
                (f.id,),
                f.budget_bytes,
                f.height,
                f.preference,
                f.video_ready,
                f.audio_ready,
            )
            for f in videos
            if f.audio
        )
        if not audio:
            plans.extend(
                (
                    (f.id,),
                    f.budget_bytes,
                    f.height,
                    f.preference,
                    f.video_ready,
                    True,
                )
                for f in videos
                if not f.audio
            )
        plans.extend(
            (
                (video.id, sound.id),
                video.budget_bytes + sound.budget_bytes
                if video.budget_bytes is not None
                and sound.budget_bytes is not None
                else None,
                video.height,
                video.preference + sound.preference,
                video.video_ready,
                sound.audio_ready,
            )
            for video in videos
            if not video.audio
            for sound in audio
        )
    else:
        plans.extend(
            ((f.id,), f.budget_bytes, 0, f.preference, False, False)
            for f in audio
        )
    feasible = [
        plan
        for plan in plans
        if plan[1] is not None and plan[1] <= limit * 0.95
    ]
    if feasible:
        if prefer_quality:
            return max(
                feasible, key=lambda plan: (plan[2], plan[4], plan[5], plan[3])
            )[0]
        feasible = [plan for plan in feasible if plan[4]] or feasible
        return max(feasible, key=lambda plan: (plan[2], plan[5], plan[3]))[0]
    unknown = [plan for plan in plans if plan[1] is None]
    if unknown:
        return min(unknown, key=lambda plan: (plan[2], plan[3]))[0]
    raise ValueError("too_large" if plans else "unsupported_source")
