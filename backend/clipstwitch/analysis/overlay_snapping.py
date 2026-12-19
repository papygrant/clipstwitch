"""Snaps an estimated cam crop onto the edges of the webcam overlay.

The webcam overlay is a fixed rectangle while the game moves underneath. In the median
of a scene's frames the game blurs out and the overlay's borders stay sharp, so each side
of the estimated crop is moved to the strongest straight edge found near it.
"""

from dataclasses import dataclass

import cv2
import numpy as np

from ..domain.geometry import NormalizedRect


@dataclass(frozen=True)
class SnappingSettings:
    # How far (fraction of the crop size) each side may move to reach an edge.
    search_ratio: float = 0.45
    # An edge must be this many times stronger than the average gradient to be trusted.
    minimum_edge_contrast: float = 3.0
    # Share of the side's length that must be on the edge (rejects short game edges).
    minimum_edge_coverage: float = 0.6


DEFAULT_SNAPPING_SETTINGS = SnappingSettings()


def median_frame(grayscale_frames: list[np.ndarray]) -> np.ndarray | None:
    if len(grayscale_frames) < 3:
        return None
    return np.median(np.stack(grayscale_frames), axis=0).astype(np.uint8)


def snap_to_overlay_edges(
    estimate: NormalizedRect, static_frame: np.ndarray, settings: SnappingSettings = DEFAULT_SNAPPING_SETTINGS
) -> NormalizedRect | None:
    """The overlay rectangle around ``estimate``, or ``None`` if no clear border is found."""
    frame_height, frame_width = static_frame.shape
    horizontal_edges = np.abs(cv2.Sobel(static_frame, cv2.CV_32F, 0, 1, ksize=3))
    vertical_edges = np.abs(cv2.Sobel(static_frame, cv2.CV_32F, 1, 0, ksize=3))
    threshold = settings.minimum_edge_contrast * float(np.mean(horizontal_edges + vertical_edges) / 2 + 1e-3)

    pixels = estimate.to_pixels(frame_width, frame_height)
    search_x = int(pixels.width * settings.search_ratio)
    search_y = int(pixels.height * settings.search_ratio)
    rows = slice(pixels.y, pixels.y + pixels.height)
    columns = slice(pixels.x, pixels.x + pixels.width)

    left = _strongest_line(vertical_edges[rows].T, pixels.x, search_x, threshold, settings, frame_width)
    right = _strongest_line(
        vertical_edges[rows].T, pixels.x + pixels.width, search_x, threshold, settings, frame_width
    )
    top = _strongest_line(horizontal_edges[:, columns], pixels.y, search_y, threshold, settings, frame_height)
    bottom = _strongest_line(
        horizontal_edges[:, columns], pixels.y + pixels.height, search_y, threshold, settings, frame_height
    )
    if None in (left, right, top, bottom) or right <= left or bottom <= top:
        return None
    return NormalizedRect(
        x=left / frame_width,
        y=top / frame_height,
        width=(right - left) / frame_width,
        height=(bottom - top) / frame_height,
    )


def _strongest_line(
    edges_by_line: np.ndarray,
    expected_position: int,
    search_distance: int,
    threshold: float,
    settings: SnappingSettings,
    limit: int,
) -> int | None:
    """The edge line (row of ``edges_by_line``) closest to the expected position, if any."""
    first = max(expected_position - search_distance, 0)
    last = min(expected_position + search_distance, limit - 1)
    if last <= first:
        return None
    coverage = (edges_by_line[first : last + 1] > threshold).mean(axis=1)
    edge_positions = np.flatnonzero(coverage >= settings.minimum_edge_coverage) + first
    if edge_positions.size == 0:
        return None
    return int(edge_positions[np.argmin(np.abs(edge_positions - expected_position))])
