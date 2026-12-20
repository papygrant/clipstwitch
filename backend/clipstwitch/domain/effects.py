"""Video effects placed on the timeline: zoom, flash, shake, colour filters, zap, animated text,
stickers, sounds and speed changes.

Every effect has a start and a duration in the time of the *source* video, like scenes and
subtitles. Each kind is its own class with its own settings; the ``kind`` field tells them apart
in JSON. To add an effect: a class here, added to ``Effect``, then its builder in
``rendering/effects/`` and its preview in ``frontend/src/preview/effects/``.
"""

from enum import StrEnum
from typing import Annotated, Literal

from pydantic import BaseModel, Field

from .colors import TWITCH_PURPLE
from .project_ids import new_id


class TimedEffect(BaseModel):
    id: str = Field(default_factory=new_id)
    start_seconds: float = Field(ge=0)
    duration_seconds: float = Field(gt=0, le=120)

    @property
    def end_seconds(self) -> float:
        return self.start_seconds + self.duration_seconds


class ZoomMotion(StrEnum):
    PUNCH = "punch"  # instant zoom, held for the whole duration
    PROGRESSIVE = "progressive"  # slow zoom in over the duration


class ZoomTarget(StrEnum):
    GAME = "game"  # the game part only: the cam and the band stay as they are
    CAM = "cam"
    WHOLE = "whole"  # the whole picture


class ZoomEffect(TimedEffect):
    kind: Literal["zoom"] = "zoom"
    zoom_factor: float = Field(default=1.3, ge=1.05, le=2.5)
    target: ZoomTarget = ZoomTarget.GAME
    # Point kept in place, in fractions (0..1) of the zoomed part.
    center_x: float = Field(default=0.5, ge=0, le=1)
    center_y: float = Field(default=0.5, ge=0, le=1)
    motion: ZoomMotion = ZoomMotion.PUNCH


class FlashEffect(TimedEffect):
    kind: Literal["flash"] = "flash"
    color: str = "#FFFFFF"
    intensity: float = Field(default=0.9, ge=0.1, le=1)


class ShakeEffect(TimedEffect):
    kind: Literal["shake"] = "shake"
    intensity: int = Field(default=5, ge=1, le=10)


class ColorFilter(StrEnum):
    BLACK_AND_WHITE = "black_and_white"
    VINTAGE = "vintage"
    SATURATED = "saturated"
    WARM = "warm"
    COLD = "cold"
    CONTRAST = "contrast"
    NEGATIVE = "negative"


class ColorFilterEffect(TimedEffect):
    kind: Literal["color_filter"] = "color_filter"
    color_filter: ColorFilter = ColorFilter.BLACK_AND_WHITE


class FadeEffect(TimedEffect):
    """A dip to a colour and back: the classic transition between two scenes."""

    kind: Literal["fade"] = "fade"
    color: str = "#000000"


class ZapEffect(TimedEffect):
    """TV channel change: static noise and colour glitches that clear up into the video."""

    kind: Literal["zap"] = "zap"


class OverlayAnimation(StrEnum):
    POP = "pop"  # grows with a small bounce
    SLIDE = "slide"  # slides in from the left
    FADE = "fade"  # fades in


class OverlayPlacement(BaseModel):
    """Where an image (text, sticker) appears on the vertical video, and how it comes in."""

    center_x: float = Field(default=0.5, ge=0, le=1)
    center_y: float = Field(default=0.3, ge=0, le=1)
    animation: OverlayAnimation = OverlayAnimation.POP


class TextEffect(TimedEffect, OverlayPlacement):
    kind: Literal["text"] = "text"
    text: str = Field(default="INCROYABLE", min_length=1, max_length=200)
    font_family: str = "Inter Black"
    font_size: int = Field(default=96, ge=20, le=240)
    text_color: str = "#FFFFFF"
    show_background: bool = True
    background_color: str = TWITCH_PURPLE
    background_opacity: float = Field(default=0.9, ge=0, le=1)


class StickerEffect(TimedEffect, OverlayPlacement):
    kind: Literal["sticker"] = "sticker"
    media_id: str
    # Width of the sticker, as a fraction of the vertical video's width.
    width_ratio: float = Field(default=0.4, ge=0.05, le=1)


class SoundEffect(TimedEffect):
    kind: Literal["sound"] = "sound"
    media_id: str
    volume: float = Field(default=1.0, ge=0, le=2)


class SpeedEffect(TimedEffect):
    """Slow motion (factor < 1) or fast forward (factor > 1), sound included."""

    kind: Literal["speed"] = "speed"
    factor: float = Field(default=0.5, ge=0.25, le=4)


Effect = Annotated[
    ZoomEffect
    | FlashEffect
    | ShakeEffect
    | ColorFilterEffect
    | FadeEffect
    | ZapEffect
    | TextEffect
    | StickerEffect
    | SoundEffect
    | SpeedEffect,
    Field(discriminator="kind"),
]


def normalize_effects(effects: list[Effect], duration_seconds: float) -> list[Effect]:
    """Sort by start, drop effects starting after the end, shorten those running past it."""
    kept = []
    for effect in sorted(effects, key=lambda effect: effect.start_seconds):
        if effect.start_seconds >= duration_seconds - 0.05:
            continue
        if effect.end_seconds > duration_seconds:
            effect = effect.model_copy(update={"duration_seconds": duration_seconds - effect.start_seconds})
        kept.append(effect)
    return kept


class SpeedSegment(BaseModel):
    start_seconds: float
    end_seconds: float
    factor: float

    @property
    def output_duration_seconds(self) -> float:
        return (self.end_seconds - self.start_seconds) / self.factor


def speed_segments(effects: list[Effect], duration_seconds: float) -> list[SpeedSegment]:
    """The source timeline cut into segments of constant speed (normal speed between effects).

    When speed effects overlap, the one that starts first wins until its end.
    """
    segments: list[SpeedSegment] = []
    cursor = 0.0
    speed_effects = sorted(
        (effect for effect in effects if isinstance(effect, SpeedEffect)), key=lambda e: e.start_seconds
    )
    for effect in speed_effects:
        start = max(effect.start_seconds, cursor)
        end = min(effect.end_seconds, duration_seconds)
        if end - start < 0.05:
            continue
        if start > cursor:
            segments.append(SpeedSegment(start_seconds=cursor, end_seconds=start, factor=1))
        segments.append(SpeedSegment(start_seconds=start, end_seconds=end, factor=effect.factor))
        cursor = end
    if duration_seconds - cursor > 0.001:
        segments.append(SpeedSegment(start_seconds=cursor, end_seconds=duration_seconds, factor=1))
    return segments


def output_duration(effects: list[Effect], duration_seconds: float) -> float:
    """Length of the exported video once slow motion and fast forward are applied."""
    return sum(segment.output_duration_seconds for segment in speed_segments(effects, duration_seconds))
