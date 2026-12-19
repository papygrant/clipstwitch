"""Geometry of the vertical (9:16) output: where the cam, the banner and the game go.

A layout is pure data. To add a new arrangement, declare another ``VerticalLayout``
and register it in ``LAYOUT_PRESETS``: the renderer and the interface read everything
from here, so nothing else has to change.
"""

from pydantic import BaseModel


class CanvasSlot(BaseModel):
    """A rectangle in output pixels."""

    x: int
    y: int
    width: int
    height: int

    @property
    def aspect_ratio(self) -> float:
        return self.width / self.height

    @property
    def bottom(self) -> int:
        return self.y + self.height


class SafeZone(BaseModel):
    """Margins (in output pixels) covered by a platform's interface: buttons, captions, tabs."""

    platform: str
    label: str
    top: int
    bottom: int
    left: int
    right: int


# Approximate interface areas on a 1080x1920 video. They move a little with each app
# update: adjust here if a platform changes its layout.
PLATFORM_SAFE_ZONES: list[SafeZone] = [
    SafeZone(platform="tiktok", label="TikTok", top=150, bottom=480, left=60, right=140),
    SafeZone(platform="instagram", label="Instagram Reels", top=220, bottom=420, left=60, right=120),
    SafeZone(platform="youtube", label="YouTube Shorts", top=150, bottom=380, left=60, right=190),
]


class VerticalLayout(BaseModel):
    id: str
    label: str
    canvas_width: int = 1080
    canvas_height: int = 1920
    cam_slot: CanvasSlot
    banner_slot: CanvasSlot
    game_slot: CanvasSlot
    # Used by scenes without a cam: a single crop covers the cam and game slots.
    single_slot: CanvasSlot
    # Vertical center of the subtitles, kept above the bottom interface of every platform.
    subtitle_center_y: int

    @property
    def canvas_aspect_ratio(self) -> float:
        return self.canvas_width / self.canvas_height


CLASSIC_LAYOUT = VerticalLayout(
    id="classic",
    label="Cam en haut, bandeau de la chaîne au milieu, jeu en bas",
    # The cam starts at the very top: the platforms' top tabs only cover the background of the room.
    cam_slot=CanvasSlot(x=0, y=0, width=1080, height=660),
    # A thick full-width band with the channel name.
    banner_slot=CanvasSlot(x=0, y=660, width=1080, height=130),
    game_slot=CanvasSlot(x=0, y=790, width=1080, height=1130),
    single_slot=CanvasSlot(x=0, y=0, width=1080, height=1920),
    subtitle_center_y=1330,
)

LAYOUT_PRESETS: dict[str, VerticalLayout] = {layout.id: layout for layout in [CLASSIC_LAYOUT]}
DEFAULT_LAYOUT_ID = CLASSIC_LAYOUT.id


def get_layout(layout_id: str) -> VerticalLayout:
    try:
        return LAYOUT_PRESETS[layout_id]
    except KeyError as error:
        raise ValueError(f"Mise en page inconnue : {layout_id}") from error
