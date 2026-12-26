"""Builds the FFmpeg filter graph that composes the vertical video.

Stages, in order:
1. each scene is trimmed, then cropped into the layout's slots (and its extra captures placed)
   over a blurred background;
2. the scenes are joined (with a crossfade or a slide where a transition is placed), then the
   content effects (zoom, shake, colour filters) are applied;
3. the full-canvas images (banner and frame, intro text, end screen) are drawn on top;
4. the screen effects (flash, fades, zap), then the animated texts and stickers;
5. the music and the sound effects are mixed in, the loudness evened out, and the time effects
   (slow motion, fast forward, freeze frames, instant replays) change the playback last.

Effects made of other effects (dramatic moment) are first replaced by them (``expand_effects``).

Times are those of the input as FFmpeg reads it: when the clip is trimmed, the caller gives the
trimmed scenes, effects and duration (see domain/trim.py).
"""

from dataclasses import dataclass, field

from ..domain.effects import Effect, InstantReplayEffect, expand_effects
from ..domain.extra_captures import EXTRA_CAPTURE_BORDER_PX, extra_capture_placement
from ..domain.geometry import NormalizedRect, fit_aspect_ratio
from ..domain.layout import CanvasSlot, VerticalLayout
from ..domain.playback_timeline import output_duration, playback_segments
from ..domain.project import AudioSettings, ExtraCapture, Scene, SceneLayout, SourceVideo
from ..domain.scene_transitions import scene_transitions
from ..domain.slot_placement import contained_placement, fills_slot
from .effects.assets import PreparedEffectAssets
from .effects.audio_effects import AudioSources, build_audio
from .effects.content_effects import apply_content_effects
from .effects.context import EffectRenderContext
from .effects.overlay_effects import apply_overlay_effects
from .effects.playback_timeline import apply_playback_timeline
from .effects.scene_transitions import join_scenes, scene_extensions
from .effects.screen_effects import apply_screen_effects
from .graph_builder import FilterGraphBuilder, GraphInput

FULL_FRAME = NormalizedRect(x=0, y=0, width=1, height=1)
BACKGROUND_DOWNSCALE = 4
BACKGROUND_BLUR_RADIUS = 12
BACKGROUND_BRIGHTNESS = -0.18


@dataclass(frozen=True)
class OverlayImage:
    """A transparent image of the canvas size, laid over the video."""

    filename: str
    start_seconds: float = 0.0
    # ``None``: up to the end of the video.
    end_seconds: float | None = None
    fade_in_seconds: float = 0.0
    fade_out_seconds: float = 0.0

    @property
    def is_timed(self) -> bool:
        return self.start_seconds > 0 or self.end_seconds is not None


@dataclass(frozen=True)
class OverlayInputs:
    """What is drawn over the composed scenes."""

    images: list[OverlayImage] = field(default_factory=list)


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
    audio: AudioSources | None = None,
) -> FilterGraph:
    effects = expand_effects(effects or [])
    effect_assets = effect_assets or PreparedEffectAssets()
    audio_sources = audio or AudioSources(settings=AudioSettings(normalize_loudness=False))
    graph = FilterGraphBuilder()
    context = EffectRenderContext(
        graph=graph,
        layout=layout,
        frame_rate=source.frame_rate,
        duration_seconds=source.duration_seconds,
    )

    transitions = scene_transitions(effects, scenes)
    scene_durations = []
    for index, scene in enumerate(scenes):
        extend_before, extend_after = scene_extensions(index, len(scenes), transitions)
        extended = scene.model_copy(
            update={
                "start_seconds": scene.start_seconds - extend_before,
                "end_seconds": scene.end_seconds + extend_after,
            }
        )
        graph.add_chain(_scene_chain(index, extended, source, layout))
        scene_durations.append(extended.end_seconds - extended.start_seconds)
    scene_labels = [f"scene{index}" for index in range(len(scenes))]
    join_scenes(graph, scene_labels, scene_durations, transitions, "composed")

    video = apply_content_effects(effects, "composed", context)
    video = _draw_overlay_images(overlays, video, context)
    video = apply_screen_effects(effects, video, context)
    video = apply_overlay_effects(effects, effect_assets.images, video, context)
    audio = build_audio(effects, effect_assets.sounds, audio_sources, source.has_audio, context)
    replay_labels = {
        effect.id: effect_assets.images[effect.id]
        for effect in effects
        if isinstance(effect, InstantReplayEffect) and effect.id in effect_assets.images
    }
    video, audio = apply_playback_timeline(
        playback_segments(effects, source.duration_seconds), video, audio, replay_labels, context
    )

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
    """Banner, frame, intro text and end screen (full-canvas images)."""
    graph = context.graph
    for image in overlays.images:
        input_index = graph.add_input(
            GraphInput(path=image.filename, options=("-loop", "1", "-framerate", f"{context.frame_rate:.3f}"))
        )
        image_label = f"{input_index}:v"
        overlay_options = "0:0:shortest=1"
        if image.is_timed:
            end = image.end_seconds if image.end_seconds is not None else context.duration_seconds
            fades = []
            if image.fade_in_seconds > 0:
                fades.append(f"fade=t=in:st={image.start_seconds:.3f}:d={image.fade_in_seconds:.3f}:alpha=1")
            if image.fade_out_seconds > 0:
                fade_start = max(end - image.fade_out_seconds, image.start_seconds)
                fades.append(f"fade=t=out:st={fade_start:.3f}:d={image.fade_out_seconds:.3f}:alpha=1")
            if fades:
                faded = graph.new_label("image")
                graph.add_chain(f"[{image_label}]format=rgba,{','.join(fades)}[{faded}]")
                image_label = faded
            overlay_options += f":enable='between(t,{image.start_seconds:.3f},{end:.3f})'"
        dressed = graph.new_label("dressed")
        graph.add_chain(f"[{video_label}][{image_label}]overlay={overlay_options}[{dressed}]")
        video_label = dressed
    return video_label


def _scene_chain(index: int, scene: Scene, source: SourceVideo, layout: VerticalLayout) -> str:
    """Filters producing the label ``scene{index}``: the scene composed on the vertical canvas."""
    label = f"s{index}"
    trimmed = (
        f"[0:v]trim=start={scene.start_seconds:.3f}:end={scene.end_seconds:.3f},"
        f"setpts=PTS-STARTPTS,fps={source.frame_rate:.3f}"
    )
    # Each part (background, cam, game, extra captures) is cropped from its own copy of the scene.
    if scene.layout is SceneLayout.SPLIT and scene.cam_crop is not None:
        slots = [
            ("cam", scene.cam_crop, layout.cam_slot, scene.cam_alignment),
            ("game", scene.game_crop, layout.game_slot, scene.game_alignment),
        ]
    else:
        slots = [("main", scene.game_crop, layout.single_slot, scene.game_alignment)]
    parts = []
    black_fills = []
    for name, crop, slot, alignment in slots:
        placement = contained_placement(crop, source.width, source.height, slot, alignment)
        parts.append((name, _crop_to_size(crop, placement, source), _overlay_at(placement)))
        if not fills_slot(placement, slot):
            black_fills.append(_black_box(slot))
    for capture_index, capture in enumerate(scene.extra_captures):
        filters, position = _extra_capture_filters(capture, source, layout)
        parts.append((f"extra{capture_index}", filters, position))

    copies = "".join(f"[{label}_{name}]" for name, _, _ in parts)
    chains = [
        f"{trimmed},split={len(parts) + 1}[{label}_bg]{copies}",
        f"[{label}_bg]{','.join([_background_filters(source, layout), *black_fills])}[{label}_with_bg]",
    ]
    composed = f"{label}_with_bg"
    for name, filters, position in parts:
        chains.append(f"[{label}_{name}]{filters}[{label}_{name}out]")
        chains.append(f"[{composed}][{label}_{name}out]{position}[{label}_with_{name}]")
        composed = f"{label}_with_{name}"
    chains.append(f"[{composed}]setsar=1[scene{index}]")
    return ";".join(chains)


def _extra_capture_filters(
    capture: ExtraCapture, source: SourceVideo, layout: VerticalLayout
) -> tuple[str, str]:
    """Crop, scale (keeping its proportions) and optional border of an extra capture, and its
    ``overlay`` filter placing it on the canvas."""
    placement = extra_capture_placement(capture, source, layout)
    pixels = capture.source_crop.to_pixels(source.width, source.height)
    filters = (
        f"crop={pixels.width}:{pixels.height}:{pixels.x}:{pixels.y},"
        f"scale={placement.width}:{placement.height}"
    )
    if capture.show_border:
        border = EXTRA_CAPTURE_BORDER_PX
        filters += (
            f",pad={placement.width + 2 * border}:{placement.height + 2 * border}:{border}:{border}"
            f":color={capture.border_color.replace('#', '0x')}"
        )
        return filters, f"overlay={placement.x - border}:{placement.y - border}"
    return filters, f"overlay={placement.x}:{placement.y}"


def _overlay_at(slot: CanvasSlot) -> str:
    return f"overlay={slot.x}:{slot.y}"


def _crop_to_size(crop: NormalizedRect, placement: CanvasSlot, source: SourceVideo) -> str:
    """Crop the source and scale it to its place in the slot (its proportions are kept)."""
    pixels = crop.to_pixels(source.width, source.height)
    return (
        f"crop={pixels.width}:{pixels.height}:{pixels.x}:{pixels.y},"
        f"scale={placement.width}:{placement.height}:flags=lanczos"
    )


def _black_box(slot: CanvasSlot) -> str:
    """The slot painted black, behind a crop that does not fill it."""
    return f"drawbox=x={slot.x}:y={slot.y}:w={slot.width}:h={slot.height}:color=black:t=fill"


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
