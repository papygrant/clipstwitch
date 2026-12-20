"""Draws a text card (the intro title, the end screen) on a transparent canvas of the video size."""

from pathlib import Path

from PIL import Image

from ..domain.layout import VerticalLayout
from ..domain.project import TextCard
from .text_box import TextBoxRenderer, TextBoxStyle, place_centered

MAXIMUM_WIDTH_RATIO = 0.92  # the box never takes more than this share of the video width


class TextCardRenderer:
    def __init__(self, fonts_dir: Path):
        self._text_boxes = TextBoxRenderer(fonts_dir)

    def render(self, card: TextCard, layout: VerticalLayout) -> Image.Image:
        canvas = Image.new("RGBA", (layout.canvas_width, layout.canvas_height), (0, 0, 0, 0))
        if not card.is_visible:
            return canvas
        style = TextBoxStyle(
            font_family=card.font_family,
            font_size=card.font_size,
            text_color=card.text_color,
            show_background=card.show_background,
            background_color=card.background_color,
            background_opacity=card.background_opacity,
        )
        box = self._text_boxes.render(card.text, style, round(layout.canvas_width * MAXIMUM_WIDTH_RATIO))
        center = (card.center_x * layout.canvas_width, card.center_y * layout.canvas_height)
        canvas.alpha_composite(box, place_centered(box, canvas.size, center))
        return canvas
