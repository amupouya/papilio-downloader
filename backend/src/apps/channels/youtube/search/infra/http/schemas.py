from __future__ import annotations

from typing import Annotated

from pydantic import (
    AliasChoices,
    AliasPath,
    BaseModel,
    Field,
    StringConstraints,
)

VideoID = Annotated[str, StringConstraints(pattern=r"^[A-Za-z0-9_-]{11}$")]
Token = Annotated[str, StringConstraints(min_length=1, max_length=8192)]
VisitorData = Annotated[
    str, StringConstraints(max_length=8192, pattern=r"^[\x21-\x7E]+$")
]
ClientVersion = Annotated[
    str, StringConstraints(max_length=40, pattern=r"^[0-9]+(?:\.[0-9]+){1,4}$")
]


class TextRun(BaseModel):
    text: str


class VideoText(BaseModel):
    simple: str | None = Field(default=None, alias="simpleText")
    runs: tuple[TextRun, ...] = ()


class Thumbnail(BaseModel):
    url: str
    width: int = 0


class VideoRenderer(BaseModel):
    video_id: VideoID = Field(alias="videoId")
    title: VideoText
    channel: VideoText | None = Field(
        default=None,
        validation_alias=AliasChoices(
            "ownerText", "longBylineText", "shortBylineText"
        ),
    )
    duration: VideoText | None = Field(default=None, alias="lengthText")
    thumbnails: tuple[Thumbnail, ...] = Field(
        default=(), validation_alias=AliasPath("thumbnail", "thumbnails")
    )
    reel_id: str | None = Field(
        default=None,
        validation_alias=AliasPath(
            "navigationEndpoint", "reelWatchEndpoint", "videoId"
        ),
    )


class ShortsRenderer(BaseModel):
    video_id: VideoID = Field(
        validation_alias=AliasPath(
            "onTap", "innertubeCommand", "reelWatchEndpoint", "videoId"
        )
    )
    title: str = Field(
        validation_alias=AliasPath("overlayMetadata", "primaryText", "content")
    )
    thumbnails: tuple[Thumbnail, ...] = Field(
        default=(),
        validation_alias=AliasPath(
            "thumbnailViewModel", "thumbnailViewModel", "image", "sources"
        ),
    )


class ResultEntry(BaseModel):
    video: dict[str, object] | None = Field(
        default=None, alias="videoRenderer"
    )
    short: dict[str, object] | None = Field(
        default=None, alias="shortsLockupViewModel"
    )
    children: tuple[ResultEntry, ...] = Field(
        default=(),
        validation_alias=AliasChoices(
            AliasPath("itemSectionRenderer", "contents"),
            AliasPath("reelShelfRenderer", "items"),
        ),
    )
    continuation: Token | None = Field(
        default=None,
        validation_alias=AliasPath(
            "continuationItemRenderer",
            "continuationEndpoint",
            "continuationCommand",
            "token",
        ),
    )


class FirstPage(BaseModel):
    entries: tuple[ResultEntry, ...] = Field(
        validation_alias=AliasPath(
            "contents",
            "twoColumnSearchResultsRenderer",
            "primaryContents",
            "sectionListRenderer",
            "contents",
        )
    )
    visitor_data: VisitorData | None = Field(
        default=None,
        validation_alias=AliasPath("responseContext", "visitorData"),
    )


class ContinuationAction(BaseModel):
    entries: tuple[ResultEntry, ...] | None = Field(
        default=None,
        validation_alias=AliasPath(
            "appendContinuationItemsAction", "continuationItems"
        ),
    )


class ContinuationPage(BaseModel):
    actions: tuple[ContinuationAction, ...] = Field(
        default=(),
        validation_alias=AliasChoices(
            "onResponseReceivedCommands", "onResponseReceivedActions"
        ),
    )
    entries: tuple[ResultEntry, ...] | None = Field(
        default=None,
        validation_alias=AliasPath(
            "continuationContents", "sectionListContinuation", "contents"
        ),
    )
    visitor_data: VisitorData | None = Field(
        default=None,
        validation_alias=AliasPath("responseContext", "visitorData"),
    )


class WebConfiguration(BaseModel):
    version: ClientVersion | None = Field(
        default=None,
        validation_alias=AliasChoices(
            AliasPath("INNERTUBE_CONTEXT", "client", "clientVersion"),
            "INNERTUBE_CLIENT_VERSION",
        ),
    )
    visitor_data: VisitorData | None = Field(
        default=None,
        validation_alias=AliasChoices(
            AliasPath("INNERTUBE_CONTEXT", "client", "visitorData"),
            "VISITOR_DATA",
        ),
    )
