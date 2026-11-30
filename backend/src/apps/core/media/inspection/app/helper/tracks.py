"""Select the real audio and video tracks from an inspection."""

from ...domain.models.inspection import MediaInspection, MediaTrack


class MediaTracks:
    @staticmethod
    def video(inspection: MediaInspection) -> MediaTrack | None:
        selected = None
        for track in inspection.tracks:
            if track.kind == "video" and not track.attached_picture:
                selected = track
                break
        return selected

    @staticmethod
    def audio(inspection: MediaInspection) -> MediaTrack | None:
        selected = None
        for track in inspection.tracks:
            if track.kind == "audio":
                selected = track
                break
        return selected
