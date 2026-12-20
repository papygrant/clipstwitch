"""Where an extra capture lands on the vertical video. Mirrored in frontend/src/domain/extraCaptures.ts."""

from .geometry import NormalizedRect
from .layout import CanvasSlot, VerticalLayout
from .project import ExtraCapture, SourceVideo

# Thickness of the optional coloured border, in output pixels.
EXTRA_CAPTURE_BORDER_PX = 6
DEFAULT_EXTRA_CAPTURE_CROP = NormalizedRect(x=0.35, y=0.35, width=0.3, height=0.3)


def extra_capture_placement(capture: ExtraCapture, source: SourceVideo, layout: VerticalLayout) -> CanvasSlot:
    """The capture's rectangle on the canvas: its width is chosen, its height keeps the crop's
    proportions, and it is shifted so that it stays inside the video."""
    crop = capture.source_crop
    crop_aspect_ratio = (crop.width * source.width) / max(crop.height * source.height, 1e-6)
    width = _even(min(capture.width * layout.canvas_width, layout.canvas_height * crop_aspect_ratio))
    height = _even(width / crop_aspect_ratio)
    x = round(capture.center_x * layout.canvas_width - width / 2)
    y = round(capture.center_y * layout.canvas_height - height / 2)
    return CanvasSlot(
        x=min(max(x, 0), layout.canvas_width - width),
        y=min(max(y, 0), layout.canvas_height - height),
        width=width,
        height=height,
    )


def _even(value: float) -> int:
    """FFmpeg's YUV 4:2:0 needs even sizes."""
    return max(2, round(value / 2) * 2)
