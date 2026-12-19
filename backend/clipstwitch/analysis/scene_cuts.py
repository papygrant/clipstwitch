"""Finds the moments where the stream switches scene (the cam may move at each cut)."""

import cv2
import numpy as np

from ..media.frame_reader import TimedFrame


class SceneCutDetector:
    """Compares color histograms of consecutive frames; a sharp drop in similarity is a cut."""

    def __init__(self, similarity_threshold: float = 0.55, minimum_scene_seconds: float = 1.0):
        self._similarity_threshold = similarity_threshold
        self._minimum_scene_seconds = minimum_scene_seconds
        self._previous_histogram: np.ndarray | None = None
        self._last_cut_seconds = 0.0
        self.cut_timestamps: list[float] = []

    def add_frame(self, frame: TimedFrame) -> None:
        histogram = _color_histogram(frame.image_bgr)
        if self._previous_histogram is not None:
            similarity = cv2.compareHist(self._previous_histogram, histogram, cv2.HISTCMP_CORREL)
            far_enough = frame.timestamp_seconds - self._last_cut_seconds >= self._minimum_scene_seconds
            if similarity < self._similarity_threshold and far_enough:
                self.cut_timestamps.append(frame.timestamp_seconds)
                self._last_cut_seconds = frame.timestamp_seconds
        self._previous_histogram = histogram


def _color_histogram(image_bgr: np.ndarray) -> np.ndarray:
    small = cv2.resize(image_bgr, (160, 90), interpolation=cv2.INTER_AREA)
    hsv = cv2.cvtColor(small, cv2.COLOR_BGR2HSV)
    histogram = cv2.calcHist([hsv], [0, 1], None, [32, 16], [0, 180, 0, 256])
    return cv2.normalize(histogram, histogram).flatten()
