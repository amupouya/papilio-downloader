from dataclasses import dataclass
from enum import StrEnum
from typing import Literal


class ButtonKey(StrEnum):
    SEARCH = "search"
    SOURCES = "sources"
    SETTINGS = "settings"
    SETTINGS_LANGUAGE = "settings_language"
    SETTINGS_MODE = "settings_mode"
    SETTINGS_VIDEO = "settings_video"
    SETTINGS_AUDIO = "settings_audio"
    HELP = "help"
    MINI_APP = "mini_app"
    ADD_TO_GROUP = "add_to_group"
    ADD_TO_CHANNEL = "add_to_channel"
    BACK = "back"
    SEARCH_YOUTUBE = "search_youtube"
    SEARCH_SOUNDCLOUD = "search_soundcloud"
    SEARCH_PINTEREST = "search_pinterest"
    SEARCH_PICK = "search_pick"
    SEARCH_AGAIN = "search_again"
    DOWNLOAD_STATUS = "download_status"
    DOWNLOAD_FORMAT_DEFAULT = "download_format_default"
    DOWNLOAD_FORMAT_ORIGINAL = "download_format_original"
    DOWNLOAD_FORMAT_AUDIO = "download_format_audio"
    DOWNLOAD_FORMAT_VIDEO = "download_format_video"
    DOWNLOAD_FORMAT_MP3 = "download_format_mp3"
    DOWNLOAD_FORMAT_INSPECT = "download_format_inspect"
    FILE_SAVED = "file_saved"
    PROMOTION_JOIN = "promotion_join"
    MEMBERSHIP_RECHECK = "membership_recheck"


type ButtonGroup = Literal["menu", "search", "downloads", "membership"]


@dataclass(frozen=True, slots=True)
class ButtonSpec:
    key: ButtonKey
    group: ButtonGroup


class ButtonCatalog:
    entries = (
        ButtonSpec(ButtonKey.SEARCH, "menu"),
        ButtonSpec(ButtonKey.SETTINGS, "menu"),
        ButtonSpec(ButtonKey.SETTINGS_LANGUAGE, "menu"),
        ButtonSpec(ButtonKey.SETTINGS_MODE, "menu"),
        ButtonSpec(ButtonKey.SETTINGS_VIDEO, "menu"),
        ButtonSpec(ButtonKey.SETTINGS_AUDIO, "menu"),
        ButtonSpec(ButtonKey.HELP, "menu"),
        ButtonSpec(ButtonKey.MINI_APP, "menu"),
        ButtonSpec(ButtonKey.ADD_TO_GROUP, "menu"),
        ButtonSpec(ButtonKey.ADD_TO_CHANNEL, "menu"),
        ButtonSpec(ButtonKey.BACK, "menu"),
        ButtonSpec(ButtonKey.SEARCH_YOUTUBE, "search"),
        ButtonSpec(ButtonKey.SEARCH_SOUNDCLOUD, "search"),
        ButtonSpec(ButtonKey.SEARCH_PINTEREST, "search"),
        ButtonSpec(ButtonKey.SEARCH_PICK, "search"),
        ButtonSpec(ButtonKey.SEARCH_AGAIN, "search"),
        ButtonSpec(ButtonKey.DOWNLOAD_STATUS, "downloads"),
        ButtonSpec(ButtonKey.DOWNLOAD_FORMAT_DEFAULT, "downloads"),
        ButtonSpec(ButtonKey.DOWNLOAD_FORMAT_ORIGINAL, "downloads"),
        ButtonSpec(ButtonKey.DOWNLOAD_FORMAT_AUDIO, "downloads"),
        ButtonSpec(ButtonKey.DOWNLOAD_FORMAT_VIDEO, "downloads"),
        ButtonSpec(ButtonKey.DOWNLOAD_FORMAT_MP3, "downloads"),
        ButtonSpec(ButtonKey.DOWNLOAD_FORMAT_INSPECT, "downloads"),
        ButtonSpec(ButtonKey.FILE_SAVED, "downloads"),
        ButtonSpec(ButtonKey.PROMOTION_JOIN, "membership"),
        ButtonSpec(ButtonKey.MEMBERSHIP_RECHECK, "membership"),
    )
