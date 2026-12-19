"""Decorative frames drawn around the whole vertical video.

A frame is a PNG with a transparent middle, stretched with "9-slice" scaling: the corners
keep their shape (and any text, like the channel tag), only the edges are stretched.
Built-in frames are declared here; the user can add their own from the interface
(see storage/frame_library.py).
"""

from pydantic import BaseModel


class SliceInsets(BaseModel):
    """Size, in the PNG's pixels, of the borders that must not be stretched."""

    left: int
    top: int
    right: int
    bottom: int

    @classmethod
    def estimated_for(cls, width: int, height: int) -> "SliceInsets":
        """Reasonable insets for a frame we know nothing about (a user upload)."""
        horizontal, vertical = round(width * 0.15), round(height * 0.05)
        return cls(left=horizontal, top=vertical, right=horizontal, bottom=vertical)


class FramePreset(BaseModel):
    id: str
    label: str
    filename: str
    insets: SliceInsets
    builtin: bool = True


BUILTIN_FRAMES: list[FramePreset] = [
    FramePreset(
        id="papy_orange",
        label="Cadre orange papy_grant",
        filename="papy-cadre-orange.png",
        insets=SliceInsets(left=130, top=30, right=130, bottom=30),
    ),
]
DEFAULT_FRAME_ID = "papy_orange"
