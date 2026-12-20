"""Test doubles for the slow or hardware-dependent parts (face model, downloads)."""

from pathlib import Path

import numpy as np

from clipstwitch.analysis.face_detection import FaceBox
from clipstwitch.media.clip_downloader import DownloadedClip, ProgressCallback


class BrightSquareFaceDetector:
    """Pretends that the bright square drawn in the test videos is a face."""

    def detect(self, image_bgr: np.ndarray) -> list[FaceBox]:
        bright_rows, bright_columns = np.nonzero(image_bgr.min(axis=2) > 200)
        if bright_rows.size == 0:
            return []
        frame_height, frame_width = image_bgr.shape[:2]
        return [
            FaceBox(
                x=float(bright_columns.min() / frame_width),
                y=float(bright_rows.min() / frame_height),
                width=float((bright_columns.max() - bright_columns.min() + 1) / frame_width),
                height=float((bright_rows.max() - bright_rows.min() + 1) / frame_height),
                score=0.9,
            )
        ]


class CopyingClipDownloader:
    """Pretends to download any link by copying a local video."""

    def __init__(self, local_video: Path):
        self._local_video = local_video

    def download(self, url: str, destination_dir: Path, report_progress: ProgressCallback) -> DownloadedClip:
        destination = destination_dir / "clip telecharge.mp4"
        destination.write_bytes(self._local_video.read_bytes())
        return DownloadedClip(path=destination, title="Clip téléchargé")
