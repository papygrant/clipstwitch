"""Rectangles used to describe crops (in the source video) and slots (in the vertical canvas)."""

from dataclasses import dataclass

from pydantic import BaseModel, Field


class NormalizedRect(BaseModel):
    """A rectangle expressed as fractions (0..1) of the source frame size.

    Normalized coordinates keep a project independent of the video resolution:
    the same crop works on a 720p preview and a 1080p export.
    """

    x: float = Field(ge=0, le=1)
    y: float = Field(ge=0, le=1)
    width: float = Field(gt=0, le=1)
    height: float = Field(gt=0, le=1)

    @property
    def center_x(self) -> float:
        return self.x + self.width / 2

    @property
    def center_y(self) -> float:
        return self.y + self.height / 2

    def intersection_over_union(self, other: "NormalizedRect") -> float:
        left, top = max(self.x, other.x), max(self.y, other.y)
        right = min(self.x + self.width, other.x + other.width)
        bottom = min(self.y + self.height, other.y + other.height)
        intersection = max(right - left, 0) * max(bottom - top, 0)
        union = self.width * self.height + other.width * other.height - intersection
        return intersection / union if union > 0 else 0.0

    def to_pixels(self, frame_width: int, frame_height: int) -> "PixelRect":
        return PixelRect(
            x=round(self.x * frame_width),
            y=round(self.y * frame_height),
            width=round(self.width * frame_width),
            height=round(self.height * frame_height),
        ).clamped_to(frame_width, frame_height)

    @classmethod
    def centered(cls, center_x: float, center_y: float, width: float, height: float) -> "NormalizedRect":
        """Build a rectangle around a center point, shifted so it stays inside the frame."""
        width = min(width, 1.0)
        height = min(height, 1.0)
        x = min(max(center_x - width / 2, 0.0), 1.0 - width)
        y = min(max(center_y - height / 2, 0.0), 1.0 - height)
        return cls(x=x, y=y, width=width, height=height)


@dataclass(frozen=True)
class PixelRect:
    """A rectangle in pixels. Width and height are kept even, as most video encoders require."""

    x: int
    y: int
    width: int
    height: int

    def clamped_to(self, frame_width: int, frame_height: int) -> "PixelRect":
        width = _even(min(max(self.width, 2), frame_width))
        height = _even(min(max(self.height, 2), frame_height))
        x = min(max(self.x, 0), frame_width - width)
        y = min(max(self.y, 0), frame_height - height)
        return PixelRect(x=x, y=y, width=width, height=height)

    @property
    def aspect_ratio(self) -> float:
        return self.width / self.height


def _even(value: int) -> int:
    return value - value % 2


def fit_aspect_ratio(
    rect: NormalizedRect, target_aspect_ratio: float, source_aspect_ratio: float
) -> NormalizedRect:
    """Shrink a rectangle around its center so that, in pixels, it has the target aspect ratio.

    ``source_aspect_ratio`` is the width/height ratio of the source frame, needed because
    normalized units are not square.
    """
    pixel_aspect_ratio = (rect.width * source_aspect_ratio) / rect.height
    if pixel_aspect_ratio > target_aspect_ratio:
        width = rect.height * target_aspect_ratio / source_aspect_ratio
        height = rect.height
    else:
        width = rect.width
        height = rect.width * source_aspect_ratio / target_aspect_ratio
    return NormalizedRect.centered(rect.center_x, rect.center_y, width, height)
