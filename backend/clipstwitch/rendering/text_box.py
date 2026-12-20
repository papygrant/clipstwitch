"""Draws a block of text, optionally on a rounded coloured box, as a tight transparent image.

Used by the intro text and by the animated text effects.
"""

import math
from dataclasses import dataclass
from pathlib import Path

from PIL import Image, ImageColor, ImageDraw

from .fonts import load_font

PADDING_RATIO = 0.45  # padding around the text, relative to the font size
CORNER_RADIUS_RATIO = 0.35
LINE_SPACING_RATIO = 0.18
MINIMUM_FONT_SIZE = 20


@dataclass(frozen=True)
class TextBoxStyle:
    font_family: str
    font_size: int
    text_color: str
    show_background: bool
    background_color: str
    background_opacity: float


class TextBoxRenderer:
    def __init__(self, fonts_dir: Path):
        self._fonts_dir = fonts_dir

    def render(self, text: str, style: TextBoxStyle, maximum_width: int) -> Image.Image:
        """The text box, as small as possible; the font shrinks until it fits ``maximum_width``."""
        measuring = ImageDraw.Draw(Image.new("RGBA", (1, 1)))
        font_size = style.font_size
        while True:
            font = load_font(self._fonts_dir, style.font_family, font_size)
            spacing = round(font_size * LINE_SPACING_RATIO)
            left, top, right, bottom = measuring.multiline_textbbox(
                (0, 0), text, font=font, spacing=spacing, align="center"
            )
            padding = round(font_size * PADDING_RATIO)
            # Pillow measures multi-line text in fractional pixels.
            box_width = math.ceil(right - left) + 2 * padding
            if box_width <= maximum_width or font_size <= MINIMUM_FONT_SIZE:
                break
            font_size -= 4

        box_height = math.ceil(bottom - top) + 2 * padding
        box = Image.new("RGBA", (box_width, box_height), (0, 0, 0, 0))
        drawing = ImageDraw.Draw(box)
        if style.show_background:
            red, green, blue = ImageColor.getrgb(style.background_color)[:3]
            drawing.rounded_rectangle(
                (0, 0, box_width - 1, box_height - 1),
                radius=round(font_size * CORNER_RADIUS_RATIO),
                fill=(red, green, blue, round(style.background_opacity * 255)),
            )
        drawing.multiline_text(
            (padding - left, padding - top),
            text,
            font=font,
            fill=style.text_color,
            spacing=spacing,
            align="center",
        )
        return box


def place_centered(
    image: Image.Image, canvas_size: tuple[int, int], center: tuple[float, float]
) -> tuple[int, int]:
    """Top-left corner that centers ``image`` on ``center`` (pixels) while keeping it inside the canvas."""
    canvas_width, canvas_height = canvas_size
    left = min(max(center[0] - image.width / 2, 0), max(canvas_width - image.width, 0))
    top = min(max(center[1] - image.height / 2, 0), max(canvas_height - image.height, 0))
    return round(left), round(top)
