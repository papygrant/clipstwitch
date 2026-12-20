"""What every effect builder needs to know about the video being exported."""

from dataclasses import dataclass

from ...domain.layout import VerticalLayout
from ..graph_builder import FilterGraphBuilder


@dataclass(frozen=True)
class EffectRenderContext:
    graph: FilterGraphBuilder
    layout: VerticalLayout
    frame_rate: float
    # Length of the composed video (source time, before speed changes).
    duration_seconds: float

    @property
    def canvas_width(self) -> int:
        return self.layout.canvas_width

    @property
    def canvas_height(self) -> int:
        return self.layout.canvas_height

    def color_source(self, color: str, duration_seconds: float) -> str:
        """A filter producing a solid colour picture of the canvas size, for ``duration_seconds``."""
        return (
            f"color=c={color.replace('#', '0x')}:s={self.canvas_width}x{self.canvas_height}"
            f":r={self.frame_rate:.3f}:d={duration_seconds:.3f},format=yuv420p"
        )
