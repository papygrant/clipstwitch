"""Video effects placed on the timeline: zoom, flash, shake, colour filters, fades, zap,
transitions between scenes, animated text, stickers, sounds, speed changes, freeze frames,
dramatic moments and instant replays.

Every effect has a start and a duration in the time of the *source* video, like the scenes
(except the freeze frame, whose duration is a pause added to the video: see
``occupies_source_time``). Each kind is its own class with its own settings; the ``kind`` field
tells them apart in JSON. To add an effect: a class here, added to ``Effect``, then its builder in
``rendering/effects/`` and its preview in ``frontend/src/preview/effects/``.
"""

from enum import StrEnum
from typing import Annotated, ClassVar, Literal

from pydantic import BaseModel, Field

from .colors import TWITCH_PURPLE
from .project_ids import new_id


class TimedEffect(BaseModel):
    id: str = Field(default_factory=new_id)
    start_seconds: float = Field(ge=0)
    duration_seconds: float = Field(gt=0, le=120)

    # False for an effect that adds time instead of covering a part of the source (freeze frame):
    # only its start has to be inside the video, and its duration is never shortened.
    occupies_source_time: ClassVar[bool] = True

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


class FadeMode(StrEnum):
    DIP = "dip"  # to the colour and back: a transition
    FADE_IN = "fade_in"  # from the colour to the picture: an opening
    FADE_OUT = "fade_out"  # from the picture to the colour: an ending


class FadeEffect(TimedEffect):
    """The picture fades to a colour (black, white...) and/or comes back from it."""

    kind: Literal["fade"] = "fade"
    color: str = "#000000"
    mode: FadeMode = FadeMode.DIP


class ZapEffect(TimedEffect):
    """TV channel change: static noise and colour glitches that clear up into the video."""

    kind: Literal["zap"] = "zap"


class TransitionStyle(StrEnum):
    CROSSFADE = "crossfade"  # the next scene appears through the current one
    SLIDE_LEFT = "slide_left"  # the next scene pushes the current one to the left
    SLIDE_RIGHT = "slide_right"
    SLIDE_UP = "slide_up"
    SLIDE_DOWN = "slide_down"


class SceneTransitionEffect(TimedEffect):
    """Passage from one scene to the next, on the scene cut closest to the middle of the effect
    (see ``domain.scene_transitions``). Without a cut inside the effect, it does nothing."""

    kind: Literal["transition"] = "transition"
    style: TransitionStyle = TransitionStyle.CROSSFADE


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


class FreezeFrameEffect(TimedEffect):
    """The picture stops at ``start_seconds`` for ``duration_seconds``, with an optional slow zoom,
    then the video goes on: the exported video gets longer by the duration."""

    kind: Literal["freeze"] = "freeze"
    occupies_source_time: ClassVar[bool] = False
    zoom_factor: float = Field(default=1.4, ge=1, le=2.5)  # 1: no zoom
    target: ZoomTarget = ZoomTarget.WHOLE
    center_x: float = Field(default=0.5, ge=0, le=1)
    center_y: float = Field(default=0.5, ge=0, le=1)


class DramaticEffect(TimedEffect):
    """Slow motion, a colour filter and a slow zoom together: see ``expand_effects``."""

    kind: Literal["dramatic"] = "dramatic"
    speed_factor: float = Field(default=0.5, ge=0.25, le=1)
    zoom_factor: float = Field(default=1.3, ge=1, le=2.5)
    target: ZoomTarget = ZoomTarget.WHOLE
    color_filter: ColorFilter = ColorFilter.BLACK_AND_WHITE


REPLAY_MAXIMUM_SECONDS = 8


class InstantReplayEffect(TimedEffect):
    """Once the moment has played, a quick rewind, then the moment again (slowed down)."""

    kind: Literal["replay"] = "replay"
    duration_seconds: float = Field(gt=0, le=REPLAY_MAXIMUM_SECONDS)
    replay_speed: float = Field(default=0.5, ge=0.25, le=1)
    show_rewind: bool = True
    show_label: bool = True


Effect = Annotated[
    ZoomEffect
    | FlashEffect
    | ShakeEffect
    | ColorFilterEffect
    | FadeEffect
    | ZapEffect
    | SceneTransitionEffect
    | TextEffect
    | StickerEffect
    | SoundEffect
    | SpeedEffect
    | FreezeFrameEffect
    | DramaticEffect
    | InstantReplayEffect,
    Field(discriminator="kind"),
]


def normalize_effects(effects: list[Effect], duration_seconds: float) -> list[Effect]:
    """Sort by start, drop effects starting after the end, shorten those running past it."""
    kept = []
    for effect in sorted(effects, key=lambda effect: effect.start_seconds):
        if effect.start_seconds >= duration_seconds - 0.05:
            continue
        if effect.occupies_source_time and effect.end_seconds > duration_seconds:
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


def expand_effects(effects: list[Effect]) -> list[Effect]:
    """Effects made of other effects replaced by them: a dramatic moment becomes a slow zoom, a
    colour filter and a slow motion over the same time. Every later stage sees simple effects."""
    expanded: list[Effect] = []
    for effect in effects:
        if not isinstance(effect, DramaticEffect):
            expanded.append(effect)
            continue
        timing = {"start_seconds": effect.start_seconds, "duration_seconds": effect.duration_seconds}
        if effect.zoom_factor > 1:
            expanded.append(
                ZoomEffect(
                    id=f"{effect.id}-zoom",
                    zoom_factor=max(effect.zoom_factor, 1.05),
                    target=effect.target,
                    motion=ZoomMotion.PROGRESSIVE,
                    **timing,
                )
            )
        expanded.append(
            ColorFilterEffect(id=f"{effect.id}-color", color_filter=effect.color_filter, **timing)
        )
        if effect.speed_factor < 1:
            expanded.append(SpeedEffect(id=f"{effect.id}-speed", factor=effect.speed_factor, **timing))
    return expanded
