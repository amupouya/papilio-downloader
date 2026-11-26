from typing import Annotated, Literal

from pydantic import BaseModel, Field, NonNegativeInt


class ViewerGuest(BaseModel):
    token: str = Field(min_length=1, max_length=8192, repr=False)


class ViewerHandshake(BaseModel):
    sid: str = Field(pattern=r"^[A-Za-z0-9_-]{1,128}$", repr=False)


class ViewerStory(BaseModel):
    id: str = Field(
        pattern=r"^(?:[A-Za-z0-9][A-Za-z0-9-]{0,63}|[0-9]{1,24}_[0-9]{1,24})$"
    )
    is_video: bool
    video_url: str | None = Field(default=None, repr=False, max_length=16000)
    display_url: str | None = Field(default=None, repr=False, max_length=16000)
    display_url_filename: str | None = None
    taken_at: NonNegativeInt | None = None

    @property
    def media_id(self) -> str | None:
        identity = self.id.partition("_")[0]
        return (
            identity if len(identity) <= 24 and identity.isdecimal() else None
        )


class ViewerAccount(BaseModel):
    id: (
        Annotated[str, Field(pattern=r"^[0-9]{1,24}$")]
        | Annotated[int, Field(strict=True, gt=0)]
        | None
    ) = None
    username: str
    is_private: Literal[False]
    reels: tuple[ViewerStory, ...] = Field(min_length=1, max_length=50)


class ViewerResult(BaseModel):
    status: Literal["success"]
    source: Literal["stories"] = Field(alias="serverType")
    username: str
    user: ViewerAccount


class ViewerEvent(BaseModel):
    data: ViewerResult
