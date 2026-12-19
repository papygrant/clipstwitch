"""The editing project: everything the user can adjust before exporting a vertical video."""

from datetime import datetime, timezone
from enum import StrEnum
from pathlib import Path
from uuid import uuid4

from pydantic import BaseModel, Field, model_validator

from .frames import DEFAULT_FRAME_ID
from .geometry import NormalizedRect
from .layout import DEFAULT_LAYOUT_ID

TWITCH_PURPLE = "#9146FF"
TWITCH_WHITE = "#FFFFFF"
TWITCH_BLACK = "#0E0E10"


def new_id() -> str:
    return uuid4().hex[:12]


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


class SourceVideo(BaseModel):
    filename: str
    duration_seconds: float
    width: int
    height: int
    frame_rate: float
    has_audio: bool

    @property
    def aspect_ratio(self) -> float:
        return self.width / self.height


class SceneLayout(StrEnum):
    SPLIT = "split"  # cam on top, game at the bottom
    SINGLE = "single"  # one crop fills the frame (no cam visible in this scene)


class Scene(BaseModel):
    """A time range of the source where the cam stays at the same place."""

    id: str = Field(default_factory=new_id)
    start_seconds: float = Field(ge=0)
    end_seconds: float = Field(gt=0)
    layout: SceneLayout = SceneLayout.SPLIT
    cam_crop: NormalizedRect | None = None
    game_crop: NormalizedRect

    @model_validator(mode="after")
    def _check_consistency(self) -> "Scene":
        if self.end_seconds <= self.start_seconds:
            raise ValueError("Une scène doit finir après son début.")
        if self.layout is SceneLayout.SPLIT and self.cam_crop is None:
            raise ValueError("Une scène cam + jeu doit avoir une zone de cam.")
        return self

    @property
    def duration_seconds(self) -> float:
        return self.end_seconds - self.start_seconds


class SubtitleCue(BaseModel):
    id: str = Field(default_factory=new_id)
    start_seconds: float = Field(ge=0)
    end_seconds: float = Field(gt=0)
    text: str


class SubtitleStyle(BaseModel):
    enabled: bool = True
    font_family: str = "Inter Black"
    font_size: int = Field(default=76, ge=20, le=200)
    text_color: str = TWITCH_WHITE
    outline_color: str = TWITCH_BLACK
    outline_width: int = Field(default=6, ge=0, le=20)
    uppercase: bool = True
    # Offset from the layout's default subtitle position, in output pixels.
    vertical_offset: int = 0


class BrandingStyle(BaseModel):
    """The channel band between the cam and the game: [Twitch logo] channel_name."""

    enabled: bool = True
    channel_name: str = "papy_grant"
    show_twitch_logo: bool = True
    font_family: str = "Inter Black"
    background_color: str = TWITCH_PURPLE
    text_color: str = TWITCH_WHITE
    # Colour of the thin lines above and below the band.
    border_color: str = TWITCH_BLACK


class IntroText(BaseModel):
    """A title shown at the start of the video, which fades out after a few seconds."""

    enabled: bool = False
    text: str = "Regarde ça !"
    duration_seconds: float = Field(default=3.0, ge=0.5, le=15)
    fade_out_seconds: float = Field(default=0.4, ge=0, le=2)
    # Center of the text box, in fractions (0..1) of the vertical video's width and height.
    center_x: float = Field(default=0.5, ge=0, le=1)
    center_y: float = Field(default=0.62, ge=0, le=1)
    font_family: str = "Inter Black"
    font_size: int = Field(default=84, ge=20, le=240)
    text_color: str = TWITCH_WHITE
    show_background: bool = True
    background_color: str = TWITCH_PURPLE
    background_opacity: float = Field(default=0.9, ge=0, le=1)

    @property
    def is_visible(self) -> bool:
        return self.enabled and bool(self.text.strip())


class ExportedVideo(BaseModel):
    """A vertical video produced from the project, wherever the user chose to save it."""

    id: str = Field(default_factory=new_id)
    path: Path
    created_at: datetime = Field(default_factory=utc_now)


class FrameStyle(BaseModel):
    """The decorative frame around the whole video (see domain/frames.py)."""

    enabled: bool = True
    frame_id: str = DEFAULT_FRAME_ID


class Project(BaseModel):
    id: str = Field(default_factory=new_id)
    name: str
    created_at: datetime = Field(default_factory=utc_now)
    updated_at: datetime = Field(default_factory=utc_now)
    source: SourceVideo
    # Absolute path of the horizontal video (in the folder chosen in the settings).
    source_path: Path
    exports: list[ExportedVideo] = Field(default_factory=list)
    layout_id: str = DEFAULT_LAYOUT_ID
    scenes: list[Scene] = Field(default_factory=list)
    subtitles: list[SubtitleCue] = Field(default_factory=list)
    subtitle_style: SubtitleStyle = Field(default_factory=SubtitleStyle)
    branding: BrandingStyle = Field(default_factory=BrandingStyle)
    frame: FrameStyle = Field(default_factory=FrameStyle)
    intro_text: IntroText = Field(default_factory=IntroText)


class ProjectEdit(BaseModel):
    """The parts of a project the interface may change. Omitted fields are left as they are."""

    name: str | None = None
    layout_id: str | None = None
    scenes: list[Scene] | None = None
    subtitles: list[SubtitleCue] | None = None
    subtitle_style: SubtitleStyle | None = None
    branding: BrandingStyle | None = None
    frame: FrameStyle | None = None
    intro_text: IntroText | None = None

    def apply_to(self, project: Project) -> Project:
        changed_fields = {
            field: getattr(self, field) for field in self.model_fields_set if getattr(self, field) is not None
        }
        return project.model_copy(update={**changed_fields, "updated_at": utc_now()})
