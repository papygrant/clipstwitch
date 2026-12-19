"""Face detection, used to find the streamer's cam in the frame.

Every detector implements ``FaceDetector``; ``create_face_detector`` picks the best one
available (MediaPipe if installed, OpenCV otherwise). A new detector only needs a
``detect`` method returning normalized boxes.
"""

import logging
import urllib.request
from dataclasses import dataclass
from pathlib import Path
from typing import Protocol

import cv2
import numpy as np

logger = logging.getLogger(__name__)

MEDIAPIPE_MODEL_URL = (
    "https://storage.googleapis.com/mediapipe-models/face_detector/"
    "blaze_face_short_range/float16/latest/blaze_face_short_range.tflite"
)
MEDIAPIPE_MODEL_FILENAME = "blaze_face_short_range.tflite"


@dataclass(frozen=True)
class FaceBox:
    """A detected face, in fractions (0..1) of the frame size."""

    x: float
    y: float
    width: float
    height: float
    score: float

    @property
    def center_x(self) -> float:
        return self.x + self.width / 2

    @property
    def center_y(self) -> float:
        return self.y + self.height / 2

    def intersection_over_union(self, other: "FaceBox") -> float:
        left, top = max(self.x, other.x), max(self.y, other.y)
        right = min(self.x + self.width, other.x + other.width)
        bottom = min(self.y + self.height, other.y + other.height)
        intersection = max(right - left, 0) * max(bottom - top, 0)
        union = self.width * self.height + other.width * other.height - intersection
        return intersection / union if union > 0 else 0.0


class FaceDetector(Protocol):
    def detect(self, image_bgr: np.ndarray) -> list[FaceBox]: ...


class TiledFaceDetector:
    """Runs a detector on overlapping tiles as well as on the whole frame.

    A cam overlay is small in a 1080p stream, and fast face models work on low-resolution
    inputs: looking at zoomed tiles finds faces that the whole frame would miss.
    """

    def __init__(self, tile_detector: FaceDetector, tile_size_ratio: float = 0.45, overlap: float = 0.3):
        self._tile_detector = tile_detector
        self._tile_size_ratio = tile_size_ratio
        self._overlap = overlap

    def detect(self, image_bgr: np.ndarray) -> list[FaceBox]:
        frame_height, frame_width = image_bgr.shape[:2]
        detections = list(self._tile_detector.detect(image_bgr))
        tile_size = int(frame_height * self._tile_size_ratio)
        for left, top in self._tile_origins(frame_width, frame_height, tile_size):
            tile = image_bgr[top : top + tile_size, left : left + tile_size]
            for box in self._tile_detector.detect(tile):
                detections.append(
                    FaceBox(
                        x=(left + box.x * tile_size) / frame_width,
                        y=(top + box.y * tile_size) / frame_height,
                        width=box.width * tile_size / frame_width,
                        height=box.height * tile_size / frame_height,
                        score=box.score,
                    )
                )
        return non_maximum_suppression(detections)

    def _tile_origins(self, frame_width: int, frame_height: int, tile_size: int) -> list[tuple[int, int]]:
        stride = max(int(tile_size * (1 - self._overlap)), 1)
        return [
            (left, top)
            for top in _positions(frame_height, tile_size, stride)
            for left in _positions(frame_width, tile_size, stride)
        ]


def _positions(length: int, tile_size: int, stride: int) -> list[int]:
    if tile_size >= length:
        return [0]
    positions = list(range(0, length - tile_size, stride))
    positions.append(length - tile_size)
    return positions


def non_maximum_suppression(boxes: list[FaceBox], overlap_threshold: float = 0.3) -> list[FaceBox]:
    kept: list[FaceBox] = []
    for box in sorted(boxes, key=lambda candidate: candidate.score, reverse=True):
        if all(box.intersection_over_union(other) < overlap_threshold for other in kept):
            kept.append(box)
    return kept


class MediaPipeFaceDetector:
    def __init__(self, model_path: Path, minimum_confidence: float = 0.6):
        from mediapipe.tasks.python import vision
        from mediapipe.tasks.python.core.base_options import BaseOptions

        options = vision.FaceDetectorOptions(
            base_options=BaseOptions(model_asset_path=str(model_path)),
            min_detection_confidence=minimum_confidence,
        )
        self._detector = vision.FaceDetector.create_from_options(options)

    def detect(self, image_bgr: np.ndarray) -> list[FaceBox]:
        import mediapipe as mp

        frame_height, frame_width = image_bgr.shape[:2]
        image_rgb = np.ascontiguousarray(cv2.cvtColor(image_bgr, cv2.COLOR_BGR2RGB))
        result = self._detector.detect(mp.Image(image_format=mp.ImageFormat.SRGB, data=image_rgb))
        return [
            FaceBox(
                x=detection.bounding_box.origin_x / frame_width,
                y=detection.bounding_box.origin_y / frame_height,
                width=detection.bounding_box.width / frame_width,
                height=detection.bounding_box.height / frame_height,
                score=detection.categories[0].score if detection.categories else 1.0,
            )
            for detection in result.detections
        ]


class OpenCvHaarFaceDetector:
    """Fallback detector shipped with OpenCV: less accurate, but needs nothing else."""

    def __init__(self) -> None:
        cascade_path = Path(cv2.data.haarcascades) / "haarcascade_frontalface_default.xml"
        self._classifier = cv2.CascadeClassifier(str(cascade_path))

    def detect(self, image_bgr: np.ndarray) -> list[FaceBox]:
        frame_height, frame_width = image_bgr.shape[:2]
        grayscale = cv2.equalizeHist(cv2.cvtColor(image_bgr, cv2.COLOR_BGR2GRAY))
        minimum_side = max(int(min(frame_width, frame_height) * 0.04), 24)
        faces = self._classifier.detectMultiScale(
            grayscale, scaleFactor=1.1, minNeighbors=6, minSize=(minimum_side, minimum_side)
        )
        return [
            FaceBox(
                x=float(x / frame_width),
                y=float(y / frame_height),
                width=float(width / frame_width),
                height=float(height / frame_height),
                score=0.7,
            )
            for (x, y, width, height) in faces
        ]


def create_face_detector(models_dir: Path) -> FaceDetector:
    try:
        model_path = _ensure_mediapipe_model(models_dir)
        logger.info("Face detection: MediaPipe")
        return TiledFaceDetector(MediaPipeFaceDetector(model_path))
    except Exception as error:  # noqa: BLE001 - any MediaPipe problem falls back to OpenCV
        logger.warning("MediaPipe unavailable (%s), using OpenCV Haar cascades", error)
        return OpenCvHaarFaceDetector()


def _ensure_mediapipe_model(models_dir: Path) -> Path:
    import mediapipe  # noqa: F401 - fail early if the package is missing

    model_path = models_dir / MEDIAPIPE_MODEL_FILENAME
    if not model_path.is_file():
        models_dir.mkdir(parents=True, exist_ok=True)
        logger.info("Downloading the MediaPipe face model to %s", model_path)
        urllib.request.urlretrieve(MEDIAPIPE_MODEL_URL, model_path)
    return model_path
