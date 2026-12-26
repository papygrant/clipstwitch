"""The editing project: everything the user can adjust before exporting a vertical video."""

from datetime import datetime
from enum import StrEnum
from pathlib import Path

from pydantic import BaseModel, Field, model_validator

from .colors import TWITCH_BLACK, TWITCH_PURPLE, TWITCH_WHITE
from .effects import Effect
from .frames import DEFAULT_FRAME_ID
from .geometry import NormalizedRect
from .layout import DEFAULT_LAYOUT_ID
from .project_ids import new_id, utc_now
from .slot_placement import SlotAlignment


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


class ExtraCapture(BaseModel):
    """One more part of the source (a scoreboard, a chat, a detail...) shown where the user wants.

    It keeps the proportions of its crop: only its width is chosen, the height follows.
    """

    id: str = Field(default_factory=new_id)
    source_crop: NormalizedRect
    # Center of the picture, in fractions (0..1) of the vertical video's width and height.
    center_x: float = Field(default=0.5, ge=0, le=1)
    center_y: float = Field(default=0.5, ge=0, le=1)
    # Width, in fractions of the vertical video's width.
    width: float = Field(default=0.45, ge=0.1, le=1)
    show_border: bool = True
    border_color: str = TWITCH_PURPLE


class Scene(BaseModel):
    """A time range of the source where the cam stays at the same place."""

    id: str = Field(default_factory=new_id)
    start_seconds: float = Field(ge=0)
    end_seconds: float = Field(gt=0)
    layout: SceneLayout = SceneLayout.SPLIT
    cam_crop: NormalizedRect | None = None
    game_crop: NormalizedRect
    # Where the cam and the game sit in their slot when their shape leaves room (see slot_placement).
    cam_alignment: SlotAlignment = Field(default_factory=SlotAlignment)
    game_alignment: SlotAlignment = Field(default_factory=SlotAlignment)
    extra_captures: list[ExtraCapture] = Field(default_factory=list)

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


class TextCard(BaseModel):
    """A block of text drawn over the video for a few seconds (the intro, the end screen)."""

    enabled: bool = False
    text: str
    duration_seconds: float = Field(default=3.0, ge=0.5, le=15)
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


class IntroText(TextCard):
    """A title shown at the start of the video, which fades out after a few seconds."""

    text: str = "Regarde ça !"
    fade_out_seconds: float = Field(default=0.4, ge=0, le=2)


class EndScreen(TextCard):
    """A call to action shown over the last seconds of the video, which fades in."""

    text: str = "Retrouve-moi en live\nsur twitch.tv/papy_grant"
    center_y: float = Field(default=0.5, ge=0, le=1)
    font_size: int = Field(default=68, ge=20, le=240)
    fade_in_seconds: float = Field(default=0.4, ge=0, le=2)


MINIMUM_CLIP_SECONDS = 0.5


class ClipTrim(BaseModel):
    """The part of the source that is exported. ``end_seconds = None``: up to the end."""

    start_seconds: float = Field(default=0, ge=0)
    end_seconds: float | None = Field(default=None, gt=0)

    def bounds(self, duration_seconds: float) -> tuple[float, float]:
        """Start and end, kept inside the video and at least ``MINIMUM_CLIP_SECONDS`` apart."""
        end = min(self.end_seconds or duration_seconds, duration_seconds)
        start = min(self.start_seconds, max(end - MINIMUM_CLIP_SECONDS, 0))
        return start, end


class AudioSettings(BaseModel):
    """The sound of the exported video."""

    # Same loudness on every video, at the level the platforms expect.
    normalize_loudness: bool = True
    # A sound of the media library played in loop under the clip.
    music_media_id: str | None = None
    music_volume: float = Field(default=0.25, ge=0, le=1)
    # The music gets quieter while the clip's own sound (the voice) is loud.
    duck_music_under_voice: bool = True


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
    branding: BrandingStyle = Field(default_factory=BrandingStyle)
    frame: FrameStyle = Field(default_factory=FrameStyle)
    intro_text: IntroText = Field(default_factory=IntroText)
    end_screen: EndScreen = Field(default_factory=EndScreen)
    effects: list[Effect] = Field(default_factory=list)
    trim: ClipTrim = Field(default_factory=ClipTrim)
    audio: AudioSettings = Field(default_factory=AudioSettings)


class ProjectEdit(BaseModel):
    """The parts of a project the interface may change. Omitted fields are left as they are."""

    name: str | None = None
    layout_id: str | None = None
    scenes: list[Scene] | None = None
    branding: BrandingStyle | None = None
    frame: FrameStyle | None = None
    intro_text: IntroText | None = None
    end_screen: EndScreen | None = None
    effects: list[Effect] | None = None
    trim: ClipTrim | None = None
    audio: AudioSettings | None = None

    def apply_to(self, project: Project) -> Project:
        changed_fields = {
            field: getattr(self, field) for field in self.model_fields_set if getattr(self, field) is not None
        }
        return project.model_copy(update={**changed_fields, "updated_at": utc_now()})
