from enum import StrEnum


class ArtifactDisposition(StrEnum):
    ARCHIVE = "archive"
    REMOVE = "remove"
    RETAIN = "retain"
