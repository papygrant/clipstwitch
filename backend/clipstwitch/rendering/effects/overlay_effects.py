"""Images laid over the video for a while, with an entrance animation: animated text, stickers.

The image (prepared by ``assets.py``) is an extra FFmpeg input. It is animated, shifted to the
effect's start, then overlaid. ``t`` is the time since the start of the effect. The preview uses
the same curves: frontend/src/preview/effects/overlayEffects.ts.
"""

from pathlib import Path

from ...domain.effects import Effect, OverlayAnimation, StickerEffect, TextEffect
from ..graph_builder import GraphInput
from .context import EffectRenderContext

ENTRANCE_SECONDS = 0.3
EXIT_FADE_SECONDS = 0.25
SLIDE_SECONDS = 0.35
# Pop: grows from POP_START_SCALE to POP_PEAK_SCALE in POP_GROW_SECONDS, then settles at 1.
POP_START_SCALE = 0.4
POP_PEAK_SCALE = 1.15
POP_GROW_SECONDS = 0.18

OverlayEffect = TextEffect | StickerEffect


def is_overlay_effect(effect: Effect) -> bool:
    return isinstance(effect, TextEffect | StickerEffect)


def pop_scale_expression(time: str = "t") -> str:
    settle_seconds = ENTRANCE_SECONDS - POP_GROW_SECONDS
    return (
        f"if(lt({time},{POP_GROW_SECONDS}),"
        f"{POP_START_SCALE}+{POP_PEAK_SCALE - POP_START_SCALE:.2f}*{time}/{POP_GROW_SECONDS},"
        f"if(lt({time},{ENTRANCE_SECONDS}),"
        f"{POP_PEAK_SCALE}-{POP_PEAK_SCALE - 1:.2f}*({time}-{POP_GROW_SECONDS})/{settle_seconds:.2f},1))"
    )


def slide_progress_expression(time: str) -> str:
    """Ease-out from 0 to 1 over SLIDE_SECONDS."""
    return f"(1-pow(1-min({time}/{SLIDE_SECONDS},1),3))"


def apply_overlay_effects(
    effects: list[Effect], images: dict[str, Path], video_label: str, context: EffectRenderContext
) -> str:
    for effect in effects:
        if is_overlay_effect(effect) and effect.id in images:
            video_label = _overlay(effect, images[effect.id], video_label, context)
    return video_label


def _overlay(effect: OverlayEffect, image: Path, video_label: str, context: EffectRenderContext) -> str:
    graph = context.graph
    duration = effect.duration_seconds
    input_index = graph.add_input(
        GraphInput(
            path=image.name,
            options=("-loop", "1", "-framerate", f"{context.frame_rate:.3f}", "-t", f"{duration:.3f}"),
        )
    )
    filters = ["format=rgba"]
    if effect.animation is OverlayAnimation.POP:
        scale = pop_scale_expression()
        filters.append(f"scale=w='max(2,2*trunc(iw*{scale}/2))':h=-2:eval=frame")
    elif effect.animation is OverlayAnimation.FADE:
        filters.append(f"fade=t=in:st=0:d={ENTRANCE_SECONDS}:alpha=1")
    if duration > ENTRANCE_SECONDS + EXIT_FADE_SECONDS:
        filters.append(f"fade=t=out:st={duration - EXIT_FADE_SECONDS:.3f}:d={EXIT_FADE_SECONDS}:alpha=1")
    filters.append(f"setpts=PTS+{effect.start_seconds:.3f}/TB")
    animated = graph.new_label("animated")
    graph.add_chain(f"[{input_index}:v]{','.join(filters)}[{animated}]")

    center_x = effect.center_x * context.canvas_width
    center_y = effect.center_y * context.canvas_height
    x = f"clip({center_x:.1f}-w/2,0,W-w)"
    y = f"clip({center_y:.1f}-h/2,0,H-h)"
    if effect.animation is OverlayAnimation.SLIDE:
        progress = slide_progress_expression(f"(t-{effect.start_seconds:.3f})")
        x = f"{x}-(1-{progress})*({center_x:.1f}+w/2)"
    output = graph.new_label("with_overlay")
    graph.add_chain(
        f"[{video_label}][{animated}]overlay=x='{x}':y='{y}':eval=frame:eof_action=pass[{output}]"
    )
    return output
