"""Builds the FFmpeg filter graph that composes the vertical video, scene by scene.

For each scene the source is trimmed, then cropped into the layout's slots over a blurred
background. The scenes are concatenated, then the banner and the subtitles are drawn on top.
"""

from dataclasses import dataclass

from ..domain.geometry import NormalizedRect, fit_aspect_ratio
from ..domain.layout import CanvasSlot, VerticalLayout
from ..domain.project import Scene, SceneLayout, SourceVideo

FULL_FRAME = NormalizedRect(x=0, y=0, width=1, height=1)
BACKGROUND_DOWNSCALE = 4
BACKGROUND_BLUR_RADIUS = 12
BACKGROUND_BRIGHTNESS = -0.18


@dataclass(frozen=True)
class OverlayInputs:
    """Labels of the optional extra inputs, ``None`` when not used."""

    banner_label: str | None
    subtitles_filename: str | None
    fonts_dirname: str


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
    if overlays.banner_label:
        banner = layout.banner_slot
        chains.append(
            f"[{current_label}][{overlays.banner_label}]overlay={banner.x}:{banner.y}:shortest=1[branded]"
        )
        current_label = "branded"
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
