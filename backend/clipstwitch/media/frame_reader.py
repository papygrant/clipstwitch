"""Random access to video frames, for analysis and previews."""

from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path

import cv2
import numpy as np


@dataclass(frozen=True)
class TimedFrame:
    timestamp_seconds: float
    image_bgr: np.ndarray


class FrameReader:
    """Thin wrapper around OpenCV's VideoCapture with time-based seeking."""

    def __init__(self, video_path: Path):
        self._capture = cv2.VideoCapture(str(video_path))
        if not self._capture.isOpened():
            raise FileNotFoundError(f"Impossible d'ouvrir la vidéo : {video_path}")

    def read_at(self, timestamp_seconds: float) -> np.ndarray | None:
        self._capture.set(cv2.CAP_PROP_POS_MSEC, timestamp_seconds * 1000)
        success, image_bgr = self._capture.read()
        return image_bgr if success else None

    def sample(self, duration_seconds: float, interval_seconds: float) -> Iterator[TimedFrame]:
        """Yield one frame every ``interval_seconds``, decoding sequentially (faster than seeking)."""
        self._capture.set(cv2.CAP_PROP_POS_MSEC, 0)
        next_timestamp = 0.0
        while next_timestamp < duration_seconds:
            success = self._capture.grab()
            if not success:
                return
            position = self._capture.get(cv2.CAP_PROP_POS_MSEC) / 1000
            if position + 1e-3 < next_timestamp:
                continue
            success, image_bgr = self._capture.retrieve()
            if success:
                yield TimedFrame(timestamp_seconds=position, image_bgr=image_bgr)
            next_timestamp += interval_seconds

    def close(self) -> None:
        self._capture.release()


@contextmanager
def open_frame_reader(video_path: Path) -> Iterator[FrameReader]:
    reader = FrameReader(video_path)
    try:
        yield reader
    finally:
        reader.close()


def encode_jpeg(image_bgr: np.ndarray, max_width: int | None = None, quality: int = 85) -> bytes:
    if max_width and image_bgr.shape[1] > max_width:
        scale = max_width / image_bgr.shape[1]
        image_bgr = cv2.resize(image_bgr, None, fx=scale, fy=scale, interpolation=cv2.INTER_AREA)
    success, buffer = cv2.imencode(".jpg", image_bgr, [cv2.IMWRITE_JPEG_QUALITY, quality])
    if not success:
        raise RuntimeError("Encodage JPEG impossible.")
    return buffer.tobytes()
