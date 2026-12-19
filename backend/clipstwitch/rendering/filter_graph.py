"""Builds the FFmpeg filter graph that composes the vertical video, scene by scene.

For each scene the source is trimmed, then cropped into the layout's slots over a blurred
background. The scenes are concatenated, then full-canvas images (banner and frame, intro
text...) and the subtitles are drawn on top.
"""

from dataclasses import dataclass, field

from ..domain.geometry import NormalizedRect, fit_aspect_ratio
from ..domain.layout import CanvasSlot, VerticalLayout
from ..domain.project import Scene, SceneLayout, SourceVideo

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
    """What is drawn over the composed scenes. Image ``i`` is FFmpeg input ``i + 1``."""

    images: list[OverlayImage] = field(default_factory=list)
    subtitles_filename: str | None = None
    fonts_dirname: str = "fonts"


def build_filter_graph(
    scenes: list[Scene],
    source: SourceVideo,
    layout: VerticalLayout,
    overlays: OverlayInputs,
    output_label: str = "video_out",
) -> str:
    chains = [_scene_chain(index, scene, source, layout) for index, scene in enumerate(scenes)]
    scene_labels = "".join(f"[scene{index}]" for index in range(len(scenes)))
    chains.append(f"{scene_labels}concat=n={len(scenes)}:v=1:a=0[composed]")

    current_label = "composed"
    for index, image in enumerate(overlays.images):
        image_label = f"{index + 1}:v"
        overlay_options = "0:0:shortest=1"
        if image.visible_seconds is not None:
            fade_start = max(image.visible_seconds - image.fade_out_seconds, 0)
            chains.append(
                f"[{image_label}]format=rgba,"
                f"fade=t=out:st={fade_start:.3f}:d={image.fade_out_seconds:.3f}:alpha=1[image{index}]"
            )
            image_label = f"image{index}"
            overlay_options += f":enable='lte(t,{image.visible_seconds:.3f})'"
        chains.append(f"[{current_label}][{image_label}]overlay={overlay_options}[dressed{index}]")
        current_label = f"dressed{index}"
    final_filters = ["format=yuv420p"]
    if overlays.subtitles_filename:
        final_filters.insert(0, f"ass={overlays.subtitles_filename}:fontsdir={overlays.fonts_dirname}")
    chains.append(f"[{current_label}]{','.join(final_filters)}[{output_label}]")
    return ";\n".join(chains)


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
