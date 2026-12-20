"""Effects on the video itself, under the banner and the frame: zoom, shake and colour filters.

The same formulas are used by the preview: frontend/src/preview/effects/contentEffects.ts.
"""

from collections.abc import Callable

from ...domain.effects import (
    ColorFilter,
    ColorFilterEffect,
    Effect,
    ShakeEffect,
    ZoomEffect,
    ZoomMotion,
    ZoomTarget,
)
from ...domain.layout import CanvasSlot
from .context import EffectRenderContext
from .windowing import apply_in_window

SHAKE_PIXELS_PER_INTENSITY = 6
SHAKE_DECAY = 0.6  # the shake loses this share of its amplitude by the end of the effect

COLOR_FILTERS: dict[ColorFilter, str] = {
    ColorFilter.BLACK_AND_WHITE: "hue=s=0",
    ColorFilter.VINTAGE: "curves=preset=vintage",
    ColorFilter.SATURATED: "eq=saturation=1.7",
    ColorFilter.WARM: "colorbalance=rs=0.12:gs=0.03:bs=-0.12",
    ColorFilter.COLD: "colorbalance=rs=-0.1:gs=0.02:bs=0.14",
    ColorFilter.CONTRAST: "eq=contrast=1.35:saturation=1.1",
    ColorFilter.NEGATIVE: "negate",
}


def _even(value: float) -> int:
    return max(2, round(value / 2) * 2)


def zoom_region(effect: ZoomEffect, context: EffectRenderContext) -> CanvasSlot:
    """The part of the vertical video that is zoomed."""
    layout = context.layout
    if effect.target is ZoomTarget.GAME:
        return layout.game_slot
    if effect.target is ZoomTarget.CAM:
        return layout.cam_slot
    return CanvasSlot(x=0, y=0, width=layout.canvas_width, height=layout.canvas_height)


def zoom_filters(effect: ZoomEffect, width: int, height: int) -> str:
    """Scale a ``width`` x ``height`` picture up, then crop it back so the chosen point stays in place."""
    crop = (
        f"crop={width}:{height}"
        f":x='(iw-{width})*{effect.center_x:.4f}':y='(ih-{height})*{effect.center_y:.4f}'"
    )
    if effect.motion is ZoomMotion.PUNCH:
        return f"scale={_even(width * effect.zoom_factor)}:{_even(height * effect.zoom_factor)},{crop}"
    # Progressive: smoothstep from 1 to the zoom factor over the duration.
    progress = f"min(t/{effect.duration_seconds:.3f},1)"
    zoom = f"(1+{effect.zoom_factor - 1:.4f}*{progress}*{progress}*(3-2*{progress}))"
    return (
        f"scale=w='2*trunc({width}*{zoom}/2)':h='2*trunc({height}*{zoom}/2)':eval=frame:flags=bicubic,{crop}"
    )


def apply_zoom(effect: ZoomEffect, context: EffectRenderContext, window: str) -> str:
    """Zoom inside the region only: it is cut out, zoomed, then put back at its place."""
    graph = context.graph
    region = zoom_region(effect, context)
    base, part = graph.new_label("zoom_base"), graph.new_label("zoom_part")
    graph.add_chain(f"[{window}]split=2[{base}][{part}]")
    zoomed = graph.new_label("zoomed")
    graph.add_chain(
        f"[{part}]crop={region.width}:{region.height}:{region.x}:{region.y},"
        f"{zoom_filters(effect, region.width, region.height)}[{zoomed}]"
    )
    output = graph.new_label("fx")
    graph.add_chain(f"[{base}][{zoomed}]overlay={region.x}:{region.y}[{output}]")
    return output


def apply_shake(effect: ShakeEffect, context: EffectRenderContext, window: str) -> str:
    return _chain(context, window, shake_filters(effect, context))


def shake_filters(effect: ShakeEffect, context: EffectRenderContext) -> str:
    """Enlarge the picture a little, then move the crop around it like a camera shake."""
    amplitude = effect.intensity * SHAKE_PIXELS_PER_INTENSITY
    margin = amplitude + 2
    width, height = context.canvas_width, context.canvas_height
    decay = f"(1-{SHAKE_DECAY}*t/{effect.duration_seconds:.3f})"
    offset_x = f"{amplitude}*{decay}*sin(2*PI*t*7.3)*cos(2*PI*t*3.1)"
    offset_y = f"{amplitude}*{decay}*sin(2*PI*t*6.1+1.3)"
    return (
        f"scale={width + 2 * margin}:{height + 2 * margin},"
        f"crop={width}:{height}:x='{margin}+{offset_x}':y='{margin}+{offset_y}'"
    )


def apply_color_filter(effect: ColorFilterEffect, context: EffectRenderContext, window: str) -> str:
    return _chain(context, window, COLOR_FILTERS[effect.color_filter])


# Effect class -> function(effect, context, window label) returning the processed label.
CONTENT_EFFECTS: dict[type, Callable[..., str]] = {
    ZoomEffect: apply_zoom,
    ShakeEffect: apply_shake,
    ColorFilterEffect: apply_color_filter,
}


def apply_content_effects(effects: list[Effect], video_label: str, context: EffectRenderContext) -> str:
    for effect in effects:
        build = CONTENT_EFFECTS.get(type(effect))
        if build is None:
            continue
        video_label = apply_in_window(
            context,
            video_label,
            effect.start_seconds,
            effect.end_seconds,
            lambda window, build=build, effect=effect: build(effect, context, window),
        )
    return video_label


def _chain(context: EffectRenderContext, input_label: str, filters: str) -> str:
    output = context.graph.new_label("fx")
    context.graph.add_chain(f"[{input_label}]{filters}[{output}]")
    return output
