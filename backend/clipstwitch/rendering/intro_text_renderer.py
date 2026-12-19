"""Draws the intro text (a title shown during the first seconds) on a transparent canvas."""

from pathlib import Path

from PIL import Image, ImageColor, ImageDraw

from ..domain.layout import VerticalLayout
from ..domain.project import IntroText
from .fonts import load_font

PADDING_RATIO = 0.45  # padding around the text, relative to the font size
CORNER_RADIUS_RATIO = 0.35
LINE_SPACING_RATIO = 0.18
MAXIMUM_WIDTH_RATIO = 0.92  # the box never takes more than this share of the video width
MINIMUM_FONT_SIZE = 20


class IntroTextRenderer:
    def __init__(self, fonts_dir: Path):
        self._fonts_dir = fonts_dir

    def render(self, intro: IntroText, layout: VerticalLayout) -> Image.Image:
        canvas = Image.new("RGBA", (layout.canvas_width, layout.canvas_height), (0, 0, 0, 0))
        if not intro.is_visible:
            return canvas
        drawing = ImageDraw.Draw(canvas)

        # Shrink the font until the text fits in the video's width.
        font_size = intro.font_size
        while True:
            font = load_font(self._fonts_dir, intro.font_family, font_size)
            spacing = round(font_size * LINE_SPACING_RATIO)
            left, top, right, bottom = drawing.multiline_textbbox(
                (0, 0), intro.text, font=font, spacing=spacing, align="center"
            )
            padding = round(font_size * PADDING_RATIO)
            box_width = right - left + 2 * padding
            if box_width <= layout.canvas_width * MAXIMUM_WIDTH_RATIO or font_size <= MINIMUM_FONT_SIZE:
                break
            font_size -= 4

        box_height = bottom - top + 2 * padding
        center_x = intro.center_x * layout.canvas_width
        center_y = intro.center_y * layout.canvas_height
        box_left = round(min(max(center_x - box_width / 2, 0), layout.canvas_width - box_width))
        box_top = round(min(max(center_y - box_height / 2, 0), layout.canvas_height - box_height))

        if intro.show_background:
            red, green, blue = ImageColor.getrgb(intro.background_color)[:3]
            drawing.rounded_rectangle(
                (box_left, box_top, box_left + box_width, box_top + box_height),
                radius=round(font_size * CORNER_RADIUS_RATIO),
                fill=(red, green, blue, round(intro.background_opacity * 255)),
            )
        drawing.multiline_text(
            (box_left + padding - left, box_top + padding - top),
            intro.text,
            font=font,
            fill=intro.text_color,
            spacing=spacing,
            align="center",
        )
        return canvas
