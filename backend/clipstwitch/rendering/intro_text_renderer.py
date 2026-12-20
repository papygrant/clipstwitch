"""Draws the intro text (a title shown during the first seconds) on a transparent canvas."""

from pathlib import Path

from PIL import Image

from ..domain.layout import VerticalLayout
from ..domain.project import IntroText
from .text_box import TextBoxRenderer, TextBoxStyle, place_centered

MAXIMUM_WIDTH_RATIO = 0.92  # the box never takes more than this share of the video width


class IntroTextRenderer:
    def __init__(self, fonts_dir: Path):
        self._text_boxes = TextBoxRenderer(fonts_dir)

    def render(self, intro: IntroText, layout: VerticalLayout) -> Image.Image:
        canvas = Image.new("RGBA", (layout.canvas_width, layout.canvas_height), (0, 0, 0, 0))
        if not intro.is_visible:
            return canvas
        style = TextBoxStyle(
            font_family=intro.font_family,
            font_size=intro.font_size,
            text_color=intro.text_color,
            show_background=intro.show_background,
            background_color=intro.background_color,
            background_opacity=intro.background_opacity,
        )
        box = self._text_boxes.render(intro.text, style, round(layout.canvas_width * MAXIMUM_WIDTH_RATIO))
        center = (intro.center_x * layout.canvas_width, intro.center_y * layout.canvas_height)
        canvas.alpha_composite(box, place_centered(box, canvas.size, center))
        return canvas
