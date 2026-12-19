"""The Twitch "glitch" logo, drawn from its vector outline so it stays sharp at any size."""

from PIL import Image, ImageDraw

# Polygons in a 24x24 design grid (from the official glyph's path).
_OUTER_SHAPE = [
    (6.0, 0.0),
    (1.714, 4.286),
    (1.714, 19.714),
    (6.857, 19.714),
    (6.857, 24.0),
    (11.143, 19.714),
    (14.571, 19.714),
    (22.286, 12.0),
    (22.286, 0.0),
]
_INNER_HOLE = [
    (20.571, 11.143),
    (17.143, 14.571),
    (13.714, 14.571),
    (10.714, 17.571),
    (10.714, 14.571),
    (6.857, 14.571),
    (6.857, 1.714),
    (20.571, 1.714),
]
_EYES = [
    [(11.571, 4.714), (13.286, 4.714), (13.286, 9.857), (11.571, 9.857)],
    [(16.286, 4.714), (18.0, 4.714), (18.0, 9.857), (16.286, 9.857)],
]
_DESIGN_SIZE = 24.0
_SUPERSAMPLING = 4


def render_twitch_logo(size: int, color: str) -> Image.Image:
    """A ``size`` x ``size`` RGBA image of the logo in ``color`` on a transparent background."""
    canvas_size = size * _SUPERSAMPLING
    scale = canvas_size / _DESIGN_SIZE

    def scaled(points: list[tuple[float, float]]) -> list[tuple[float, float]]:
        return [(x * scale, y * scale) for x, y in points]

    mask = Image.new("L", (canvas_size, canvas_size), 0)
    drawing = ImageDraw.Draw(mask)
    drawing.polygon(scaled(_OUTER_SHAPE), fill=255)
    drawing.polygon(scaled(_INNER_HOLE), fill=0)
    for eye in _EYES:
        drawing.polygon(scaled(eye), fill=255)
    mask = mask.resize((size, size), Image.Resampling.LANCZOS)

    logo = Image.new("RGBA", (size, size), color)
    logo.putalpha(mask)
    return logo
