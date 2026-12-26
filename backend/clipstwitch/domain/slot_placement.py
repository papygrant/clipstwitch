"""Where the cam or the game lands inside its slot of the vertical video.

The crop chosen in the horizontal video can have any shape. It is never stretched nor cut: it
fills its slot in one direction, and the rest of the slot is black. Where it sits in the free
space is the user's choice (``SlotAlignment``: 0 = left / top, 1 = right / bottom).
The preview uses the same rules: frontend/src/domain/slotPlacement.ts.
"""

import math

from pydantic import BaseModel, Field

from .geometry import NormalizedRect
from .layout import CanvasSlot


class SlotAlignment(BaseModel):
    x: float = Field(default=0.5, ge=0, le=1)
    y: float = Field(default=0.5, ge=0, le=1)


# A crop this close to the slot's shape fills it (the difference is not visible): crops drawn with
# the slot's proportions would otherwise get a thin black line from rounding.
SAME_SHAPE_TOLERANCE = 0.01


def _even(value: float) -> int:
    """Nearest even size, halves rounded up like the preview's ``Math.round``."""
    return max(2, math.floor(value / 2 + 0.5) * 2)


def contained_placement(
    crop: NormalizedRect, source_width: int, source_height: int, slot: CanvasSlot, alignment: SlotAlignment
) -> CanvasSlot:
    """The rectangle of the slot covered by the crop, at its proportions."""
    crop_aspect_ratio = (crop.width * source_width) / max(crop.height * source_height, 1e-6)
    if abs(crop_aspect_ratio / slot.aspect_ratio - 1) <= SAME_SHAPE_TOLERANCE:
        return slot
    if crop_aspect_ratio >= slot.aspect_ratio:
        width, height = slot.width, min(_even(slot.width / crop_aspect_ratio), slot.height)
    else:
        width, height = min(_even(slot.height * crop_aspect_ratio), slot.width), slot.height
    return CanvasSlot(
        x=slot.x + math.floor((slot.width - width) * alignment.x + 0.5),
        y=slot.y + math.floor((slot.height - height) * alignment.y + 0.5),
        width=width,
        height=height,
    )


def fills_slot(placement: CanvasSlot, slot: CanvasSlot) -> bool:
    return placement.width >= slot.width and placement.height >= slot.height
