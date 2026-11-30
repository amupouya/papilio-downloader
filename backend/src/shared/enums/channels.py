"""Canonical download channels shared by routing and reporting."""

from enum import StrEnum


class DownloadChannel(StrEnum):
    DIRECT = "direct"
    PUBLIC_PAGE = "public-page"
    YOUTUBE = "youtube"
    INSTAGRAM = "instagram"
    X = "x"
    THREADS = "threads"
    PINTEREST = "pinterest"
    SOUNDCLOUD = "soundcloud"
    SPOTIFY = "spotify"
    TIKTOK = "tiktok"
    RADIOJAVAN = "radiojavan"
    PH = "ph"
