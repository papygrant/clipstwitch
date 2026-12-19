"""Maps the font family names used in a project to the font files shipped in assets/fonts."""

from pathlib import Path

from PIL import ImageFont

FONT_FILES = {
    "Inter SemiBold": "Inter-SemiBold.ttf",
    "Inter ExtraBold": "Inter-ExtraBold.ttf",
    "Inter Black": "Inter-Black.ttf",
}
DEFAULT_FONT_FAMILY = "Inter ExtraBold"


def font_path(fonts_dir: Path, font_family: str) -> Path:
    return fonts_dir / FONT_FILES.get(font_family, FONT_FILES[DEFAULT_FONT_FAMILY])


def load_font(fonts_dir: Path, font_family: str, size: int) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(str(font_path(fonts_dir, font_family)), size)
