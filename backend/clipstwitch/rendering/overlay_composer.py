"""Composes everything drawn on top of the video ("habillage") into one transparent image.

The export lays this image over the composed scenes, and the editor's preview shows the very
same image, so what the user sees is what gets exported.
"""

from pathlib import Path

from PIL import Image

from ..domain.frames import FramePreset
from ..domain.layout import VerticalLayout
from ..domain.project import BrandingStyle, FrameStyle
from ..storage.frame_library import FrameLibrary
from .banner_renderer import BannerRenderer


class OverlayComposer:
    def __init__(self, fonts_dir: Path, frame_library: FrameLibrary):
        self._frame_library = frame_library
        self._banner_renderer = BannerRenderer(fonts_dir)

    def compose(self, branding: BrandingStyle, frame: FrameStyle, layout: VerticalLayout) -> Image.Image:
        overlay = Image.new("RGBA", (layout.canvas_width, layout.canvas_height), (0, 0, 0, 0))
        if branding.enabled:
            banner = self._banner_renderer.render(branding, layout.banner_slot)
            overlay.alpha_composite(banner, (layout.banner_slot.x, layout.banner_slot.y))
        preset = self._selected_frame(frame)
        if preset is not None:
            source = Image.open(self._frame_library.image_path(preset)).convert("RGBA")
            overlay.alpha_composite(nine_slice(source, preset, overlay.size))
        return overlay

    def is_empty(self, branding: BrandingStyle, frame: FrameStyle) -> bool:
        return not branding.enabled and self._selected_frame(frame) is None

    def _selected_frame(self, frame: FrameStyle) -> FramePreset | None:
        return self._frame_library.find(frame.frame_id) if frame.enabled else None


def nine_slice(source: Image.Image, preset: FramePreset, size: tuple[int, int]) -> Image.Image:
    """Stretch ``source`` to ``size``, keeping its corners undistorted.

    The corners are scaled so that the frame's width matches the canvas width.
    """
    insets = preset.insets
    width, height = size
    source_width, source_height = source.size
    scale = width / source_width
    source_columns = [0, insets.left, source_width - insets.right, source_width]
    source_rows = [0, insets.top, source_height - insets.bottom, source_height]
    target_columns = _target_cuts(width, insets.left, insets.right, scale)
    target_rows = _target_cuts(height, insets.top, insets.bottom, scale)

    result = Image.new("RGBA", size, (0, 0, 0, 0))
    for row in range(3):
        for column in range(3):
            piece = source.crop(
                (source_columns[column], source_rows[row], source_columns[column + 1], source_rows[row + 1])
            )
            piece_size = (
                target_columns[column + 1] - target_columns[column],
                target_rows[row + 1] - target_rows[row],
            )
            if piece.width and piece.height and piece_size[0] > 0 and piece_size[1] > 0:
                resized = piece.resize(piece_size, Image.Resampling.LANCZOS)
                result.alpha_composite(resized, (target_columns[column], target_rows[row]))
    return result


def _target_cuts(length: int, start_inset: int, end_inset: int, scale: float) -> list[int]:
    return [0, round(start_inset * scale), length - round(end_inset * scale), length]
