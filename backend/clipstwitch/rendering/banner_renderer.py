"""Draws the channel band shown between the cam and the game.

A full-width, high-contrast band so the channel is recognisable at a glance:

    ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
          [Twitch logo]  papy_grant
    ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
"""

from pathlib import Path

from PIL import Image, ImageDraw

from ..domain.layout import CanvasSlot
from ..domain.project import BrandingStyle
from .fonts import load_font
from .twitch_logo import render_twitch_logo

BORDER_THICKNESS = 6
HORIZONTAL_MARGIN = 40
TEXT_HEIGHT_RATIO = 0.5
LOGO_TO_TEXT_RATIO = 1.1
GAP_TO_TEXT_RATIO = 0.35
TEXT_OUTLINE_RATIO = 0.07
MINIMUM_FONT_SIZE = 18


class BannerRenderer:
    def __init__(self, fonts_dir: Path):
        self._fonts_dir = fonts_dir

    def render(self, branding: BrandingStyle, slot: CanvasSlot) -> Image.Image:
        """An image of the slot's size with the band drawn on it (transparent when disabled)."""
        banner = Image.new("RGBA", (slot.width, slot.height), (0, 0, 0, 0))
        if not branding.enabled:
            return banner
        self._draw_band(banner, branding)
        self._draw_channel(banner, branding)
        return banner

    @staticmethod
    def _draw_band(banner: Image.Image, branding: BrandingStyle) -> None:
        drawing = ImageDraw.Draw(banner)
        width, height = banner.size
        drawing.rectangle((0, 0, width, height), fill=branding.background_color)
        drawing.rectangle((0, 0, width, BORDER_THICKNESS - 1), fill=branding.border_color)
        drawing.rectangle((0, height - BORDER_THICKNESS, width, height), fill=branding.border_color)

    def _draw_channel(self, banner: Image.Image, branding: BrandingStyle) -> None:
        """Logo and channel name, centered; the font shrinks until the name fits."""
        font_size = round(banner.height * TEXT_HEIGHT_RATIO)
        while True:
            font = load_font(self._fonts_dir, branding.font_family, font_size)
            outline_width = max(round(font_size * TEXT_OUTLINE_RATIO), 2)
            text_left, _, text_right, _ = font.getbbox(branding.channel_name, stroke_width=outline_width)
            logo_size = round(font_size * LOGO_TO_TEXT_RATIO) if branding.show_twitch_logo else 0
            gap = round(font_size * GAP_TO_TEXT_RATIO) if branding.show_twitch_logo else 0
            content_width = logo_size + gap + (text_right - text_left)
            fits = content_width <= banner.width - 2 * HORIZONTAL_MARGIN
            if fits or font_size <= MINIMUM_FONT_SIZE:
                break
            font_size -= 2

        left = (banner.width - content_width) // 2
        center_y = banner.height // 2
        if branding.show_twitch_logo:
            banner.alpha_composite(
                render_twitch_logo(logo_size, branding.text_color), (left, center_y - logo_size // 2)
            )
        ImageDraw.Draw(banner).text(
            (left + logo_size + gap - text_left, center_y),
            branding.channel_name,
            font=font,
            fill=branding.text_color,
            anchor="lm",
            stroke_width=outline_width,
            stroke_fill=branding.border_color,
        )
