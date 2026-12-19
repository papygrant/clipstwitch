"""Draws the channel banner (Twitch logo + channel name) shown between the cam and the game."""

from pathlib import Path

from PIL import Image, ImageDraw

from ..domain.layout import CanvasSlot
from ..domain.project import BrandingStyle
from .fonts import load_font
from .twitch_logo import render_twitch_logo


class BannerRenderer:
    PILL_HEIGHT_RATIO = 0.78
    TEXT_HEIGHT_RATIO = 0.42
    HORIZONTAL_PADDING_RATIO = 0.45
    LOGO_GAP_RATIO = 0.22

    def __init__(self, fonts_dir: Path):
        self._fonts_dir = fonts_dir

    def render(self, branding: BrandingStyle, slot: CanvasSlot) -> Image.Image:
        """A transparent image of the slot's size with a centered rounded pill."""
        banner = Image.new("RGBA", (slot.width, slot.height), (0, 0, 0, 0))
        if not branding.enabled:
            return banner

        pill_height = round(slot.height * self.PILL_HEIGHT_RATIO)
        font = load_font(self._fonts_dir, branding.font_family, round(pill_height * self.TEXT_HEIGHT_RATIO))
        text_box = font.getbbox(branding.channel_name)
        text_width = text_box[2] - text_box[0]
        logo_size = round(pill_height * 0.5) if branding.show_twitch_logo else 0
        logo_gap = round(pill_height * self.LOGO_GAP_RATIO) if branding.show_twitch_logo else 0
        padding = round(pill_height * self.HORIZONTAL_PADDING_RATIO)

        content_width = logo_size + logo_gap + text_width
        pill_width = min(content_width + 2 * padding, slot.width)
        pill_left = (slot.width - pill_width) // 2
        pill_top = (slot.height - pill_height) // 2

        drawing = ImageDraw.Draw(banner)
        drawing.rounded_rectangle(
            (pill_left, pill_top, pill_left + pill_width, pill_top + pill_height),
            radius=pill_height // 2,
            fill=branding.background_color,
        )
        content_left = pill_left + (pill_width - content_width) // 2
        if branding.show_twitch_logo:
            logo = render_twitch_logo(logo_size, branding.text_color)
            banner.alpha_composite(logo, (content_left, pill_top + (pill_height - logo_size) // 2))
        drawing.text(
            (content_left + logo_size + logo_gap, slot.height / 2),
            branding.channel_name,
            font=font,
            fill=branding.text_color,
            anchor="lm",
        )
        return banner
