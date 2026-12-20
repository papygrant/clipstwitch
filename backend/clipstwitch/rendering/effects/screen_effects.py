"""Effects on the whole picture, banner included: flash, fades and zap.

Each one mixes the picture with something else (a colour, TV static) with a weight that changes
over the effect. ``T`` is the time since the start of the effect. The preview uses the same
weights: frontend/src/preview/effects/screenEffects.ts.
"""

from collections.abc import Callable

from ...domain.effects import Effect, FadeEffect, FadeMode, FlashEffect, ZapEffect
from .context import EffectRenderContext
from .windowing import apply_in_window

# Zap timeline, as fractions of its duration: full static, then static clearing, then glitches clearing.
ZAP_STATIC_HOLD = 0.15
ZAP_STATIC_CLEAR = 0.55
ZAP_GLITCH_HOLD = 0.3
ZAP_RGB_SHIFT_PIXELS = 18


def _mix_with(context: EffectRenderContext, video: str, layer: str, weight: str) -> str:
    """``video`` mixed with ``layer``: weight 0 = only the video, 1 = only the layer."""
    output = context.graph.new_label("mix")
    context.graph.add_chain(f"[{video}][{layer}]blend=all_expr='A+(B-A)*({weight})':shortest=1[{output}]")
    return output


def _color_layer(context: EffectRenderContext, color: str, duration: float) -> str:
    label = context.graph.new_label("color")
    context.graph.add_chain(f"{context.color_source(color, duration)}[{label}]")
    return label


def flash(effect: FlashEffect, context: EffectRenderContext, window: str) -> str:
    """The colour appears at once, then fades away."""
    layer = _color_layer(context, effect.color, effect.duration_seconds)
    weight = f"{effect.intensity:.3f}*max(0,1-T/{effect.duration_seconds:.3f})"
    return _mix_with(context, _as_yuv(context, window), layer, weight)


# Weight of the fade colour, by mode, for an effect lasting ``d`` seconds.
FADE_WEIGHTS: dict[FadeMode, Callable[[str], str]] = {
    FadeMode.DIP: lambda d: f"max(0,1-abs(2*T/{d}-1))",  # to the colour at the middle, then back
    FadeMode.FADE_IN: lambda d: f"max(0,1-T/{d})",  # from the colour to the picture
    FadeMode.FADE_OUT: lambda d: f"min(1,T/{d})",  # from the picture to the colour
}


def fade(effect: FadeEffect, context: EffectRenderContext, window: str) -> str:
    layer = _color_layer(context, effect.color, effect.duration_seconds)
    weight = FADE_WEIGHTS[effect.mode](f"{effect.duration_seconds:.3f}")
    return _mix_with(context, _as_yuv(context, window), layer, weight)


def zap(effect: ZapEffect, context: EffectRenderContext, window: str) -> str:
    """TV channel change: grey static, then colour-shifted picture, then the clean picture."""
    graph = context.graph
    duration = effect.duration_seconds
    clean, glitched = graph.new_label("zap_clean"), graph.new_label("zap_glitched")
    graph.add_chain(f"[{_as_yuv(context, window)}]split=2[{clean}][{glitched}]")
    shifted = graph.new_label("zap_shifted")
    graph.add_chain(
        f"[{glitched}]rgbashift=rh=-{ZAP_RGB_SHIFT_PIXELS}:bh={ZAP_RGB_SHIFT_PIXELS}:gv=4,"
        f"eq=brightness=0.06,format=yuv420p[{shifted}]"
    )
    static = graph.new_label("zap_static")
    graph.add_chain(f"{context.color_source('#808080', duration)},noise=c0s=100:allf=t+u[{static}]")
    static_weight = _ramp_down(ZAP_STATIC_HOLD * duration, ZAP_STATIC_CLEAR * duration)
    glitch = _mix_with(context, shifted, static, static_weight)
    return _mix_with(context, clean, glitch, _ramp_down(ZAP_GLITCH_HOLD * duration, duration))


def _ramp_down(hold_until: float, zero_at: float) -> str:
    """1 until ``hold_until``, then linearly down to 0 at ``zero_at``."""
    return f"clip(1-(T-{hold_until:.3f})/{max(zero_at - hold_until, 0.001):.3f},0,1)"


def _as_yuv(context: EffectRenderContext, label: str) -> str:
    output = context.graph.new_label("yuv")
    context.graph.add_chain(f"[{label}]format=yuv420p[{output}]")
    return output


SCREEN_EFFECTS: dict[type, Callable[..., str]] = {
    FlashEffect: flash,
    FadeEffect: fade,
    ZapEffect: zap,
}


def apply_screen_effects(effects: list[Effect], video_label: str, context: EffectRenderContext) -> str:
    for effect in effects:
        build = SCREEN_EFFECTS.get(type(effect))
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
