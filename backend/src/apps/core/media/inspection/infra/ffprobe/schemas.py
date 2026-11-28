from pydantic import BaseModel, Field, NonNegativeFloat, PositiveInt


class StreamDisposition(BaseModel):
    attached_pic: bool = False


class MediaStream(BaseModel):
    codec_type: str
    codec_name: str | None = None
    width: PositiveInt | None = None
    height: PositiveInt | None = None
    bit_rate: PositiveInt | None = None
    duration: NonNegativeFloat | None = None
    disposition: StreamDisposition = Field(default_factory=StreamDisposition)


class ContainerFacts(BaseModel):
    duration: NonNegativeFloat | None = None


class MediaFacts(BaseModel):
    streams: tuple[MediaStream, ...]
    container: ContainerFacts = Field(
        default_factory=ContainerFacts, alias="format"
    )
