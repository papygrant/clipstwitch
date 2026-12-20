"""The user's own media used by effects: images (stickers) and sounds."""

from enum import StrEnum

from pydantic import BaseModel, Field

from .project_ids import new_id


class MediaKind(StrEnum):
    IMAGE = "image"
    SOUND = "sound"


class MediaAsset(BaseModel):
    id: str = Field(default_factory=new_id)
    label: str
    kind: MediaKind
    filename: str
    # Images: size in pixels. Sounds: length in seconds.
    width: int | None = None
    height: int | None = None
    duration_seconds: float | None = None
