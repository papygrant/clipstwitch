"""Builds the FFmpeg filter graph that composes the vertical video.

Stages, in order:
1. each scene is trimmed, then cropped into the layout's slots over a blurred background;
2. the scenes are joined, then the content effects (zoom, shake, colour filters) are applied;
3. the full-canvas images (banner and frame, intro text) and the subtitles are drawn on top;
4. the screen effects (flash, fade, zap), then the animated texts and stickers;
5. the sound effects are mixed in, and slow motion / fast forward change the pace last.
"""

from dataclasses import dataclass, field

from ..domain.effects import Effect, output_duration, speed_segments
from ..domain.geometry import NormalizedRect, fit_aspect_ratio
from ..domain.layout import CanvasSlot, VerticalLayout
from ..domain.project import Scene, SceneLayout, SourceVideo
from .effects.assets import PreparedEffectAssets
from .effects.audio_effects import build_audio
from .effects.content_effects import apply_content_effects
from .effects.context import EffectRenderContext
from .effects.overlay_effects import apply_overlay_effects
from .effects.screen_effects import apply_screen_effects
from .effects.speed_ramp import apply_speed_ramp
from .graph_builder import FilterGraphBuilder, GraphInput

FULL_FRAME = NormalizedRect(x=0, y=0, width=1, height=1)
BACKGROUND_DOWNSCALE = 4
BACKGROUND_BLUR_RADIUS = 12
BACKGROUND_BRIGHTNESS = -0.18


@dataclass(frozen=True)
class OverlayImage:
    """A transparent image of the canvas size, laid over the video."""

    filename: str
    # Shown only during the first seconds (then faded out); ``None`` = the whole video.
    visible_seconds: float | None = None
    fade_out_seconds: float = 0.0


@dataclass(frozen=True)
class OverlayInputs:
    """What is drawn over the composed scenes."""

    images: list[OverlayImage] = field(default_factory=list)
    subtitles_filename: str | None = None
    fonts_dirname: str = "fonts"


@dataclass(frozen=True)
class FilterGraph:
    text: str
    # Extra FFmpeg inputs, after the source video (input 0).
    inputs: list[GraphInput]
    video_label: str
    # ``None`` when the video has no sound.
    audio_label: str | None
    # Length of the exported video, once speed effects are applied.
    duration_seconds: float


def build_filter_graph(
    scenes: list[Scene],
    source: SourceVideo,
    layout: VerticalLayout,
    overlays: OverlayInputs,
    effects: list[Effect] | None = None,
    effect_assets: PreparedEffectAssets | None = None,
) -> FilterGraph:
    effects = effects or []
    effect_assets = effect_assets or PreparedEffectAssets()
    graph = FilterGraphBuilder()
    context = EffectRenderContext(
        graph=graph,
        layout=layout,
        frame_rate=source.frame_rate,
        duration_seconds=source.duration_seconds,
    )

    for index, scene in enumerate(scenes):
        graph.add_chain(_scene_chain(index, scene, source, layout))
    scene_labels = "".join(f"[scene{index}]" for index in range(len(scenes)))
    graph.add_chain(f"{scene_labels}concat=n={len(scenes)}:v=1:a=0,format=yuv420p[composed]")

    video = apply_content_effects(effects, "composed", context)
    video = _draw_overlay_images(overlays, video, context)
    video = apply_screen_effects(effects, video, context)
    video = apply_overlay_effects(effects, effect_assets.images, video, context)
    audio = build_audio(effects, effect_assets.sounds, source.has_audio, context)
    video, audio = apply_speed_ramp(speed_segments(effects, source.duration_seconds), video, audio, context)

    graph.add_chain(f"[{video}]format=yuv420p[video_out]")
    if audio is not None:
        graph.add_chain(f"[{audio}]anull[audio_out]")
    return FilterGraph(
        text=graph.build(),
        inputs=graph.inputs,
        video_label="video_out",
        audio_label="audio_out" if audio is not None else None,
        duration_seconds=output_duration(effects, source.duration_seconds),
    )


def _draw_overlay_images(overlays: OverlayInputs, video_label: str, context: EffectRenderContext) -> str:
    """Banner, frame and intro text (full-canvas images), then the subtitles."""
    graph = context.graph
    for image in overlays.images:
        input_index = graph.add_input(
            GraphInput(path=image.filename, options=("-loop", "1", "-framerate", f"{context.frame_rate:.3f}"))
        )
        image_label = f"{input_index}:v"
        overlay_options = "0:0:shortest=1"
        if image.visible_seconds is not None:
            fade_start = max(image.visible_seconds - image.fade_out_seconds, 0)
            faded = graph.new_label("image")
            graph.add_chain(
                f"[{image_label}]format=rgba,"
                f"fade=t=out:st={fade_start:.3f}:d={image.fade_out_seconds:.3f}:alpha=1[{faded}]"
            )
            image_label = faded
            overlay_options += f":enable='lte(t,{image.visible_seconds:.3f})'"
        dressed = graph.new_label("dressed")
        graph.add_chain(f"[{video_label}][{image_label}]overlay={overlay_options}[{dressed}]")
        video_label = dressed
    if overlays.subtitles_filename:
        subtitled = graph.new_label("subtitled")
        graph.add_chain(
            f"[{video_label}]ass={overlays.subtitles_filename}:fontsdir={overlays.fonts_dirname}[{subtitled}]"
        )
        video_label = subtitled
    return video_label


def _scene_chain(index: int, scene: Scene, source: SourceVideo, layout: VerticalLayout) -> str:
    """Filters producing the label ``scene{index}``: the scene composed on the vertical canvas."""
    label = f"s{index}"
    trimmed = (
        f"[0:v]trim=start={scene.start_seconds:.3f}:end={scene.end_seconds:.3f},"
        f"setpts=PTS-STARTPTS,fps={source.frame_rate:.3f}"
    )
    background = f"[{label}_bg]{_background_filters(source, layout)}[{label}_bgout]"

    if scene.layout is SceneLayout.SPLIT and scene.cam_crop is not None:
        cam = _crop_into_slot(scene.cam_crop, layout.cam_slot, source)
        game = _crop_into_slot(scene.game_crop, layout.game_slot, source)
        return ";".join(
            [
                f"{trimmed},split=3[{label}_bg][{label}_cam][{label}_game]",
                background,
                f"[{label}_cam]{cam}[{label}_camout]",
                f"[{label}_game]{game}[{label}_gameout]",
                f"[{label}_bgout][{label}_camout]{_overlay_at(layout.cam_slot)}[{label}_withcam]",
                f"[{label}_withcam][{label}_gameout]{_overlay_at(layout.game_slot)},setsar=1[scene{index}]",
            ]
        )

    single = _crop_into_slot(scene.game_crop, layout.single_slot, source)
    return ";".join(
        [
            f"{trimmed},split=2[{label}_bg][{label}_main]",
            background,
            f"[{label}_main]{single}[{label}_mainout]",
            f"[{label}_bgout][{label}_mainout]{_overlay_at(layout.single_slot)},setsar=1[scene{index}]",
        ]
    )


def _overlay_at(slot: CanvasSlot) -> str:
    return f"overlay={slot.x}:{slot.y}"


def _crop_into_slot(crop: NormalizedRect, slot: CanvasSlot, source: SourceVideo) -> str:
    """Crop the source (forced to the slot's aspect ratio) and scale it to the slot."""
    fitted = fit_aspect_ratio(crop, slot.aspect_ratio, source.aspect_ratio)
    pixels = fitted.to_pixels(source.width, source.height)
    return (
        f"crop={pixels.width}:{pixels.height}:{pixels.x}:{pixels.y},"
        f"scale={slot.width}:{slot.height}:flags=lanczos"
    )


def _background_filters(source: SourceVideo, layout: VerticalLayout) -> str:
    """A darkened, blurred fill of the whole canvas, computed at low resolution (cheap)."""
    fitted = fit_aspect_ratio(FULL_FRAME, layout.canvas_aspect_ratio, source.aspect_ratio)
    pixels = fitted.to_pixels(source.width, source.height)
    small_width = layout.canvas_width // BACKGROUND_DOWNSCALE
    small_height = layout.canvas_height // BACKGROUND_DOWNSCALE
    return (
        f"crop={pixels.width}:{pixels.height}:{pixels.x}:{pixels.y},"
        f"scale={small_width}:{small_height},boxblur={BACKGROUND_BLUR_RADIUS}:2,"
        f"eq=brightness={BACKGROUND_BRIGHTNESS},scale={layout.canvas_width}:{layout.canvas_height}"
    )
