"""Automatic first draft of the scenes: where the cam is, and when it moves.

Pipeline:
    1. sample the video a few times per second;
    2. detect scene cuts (color change) and faces on each sample;
    3. cut the timeline at scene cuts and wherever the main face jumps elsewhere;
    4. in each scene, frame the cam around the persistent face (snapped onto the
       overlay's borders when they are visible), or fall back to a single crop when no
       cam is visible;
    5. merge neighbouring scenes that ended up with the same framing.
The user then fixes whatever the heuristics got wrong in the interface.
"""

from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path

import cv2
import numpy as np

from ..domain.geometry import NormalizedRect, fit_aspect_ratio
from ..domain.layout import VerticalLayout
from ..domain.project import Scene, SceneLayout, SourceVideo
from ..domain.scene_timeline import centered_game_crop, normalize_timeline
from ..media.frame_reader import open_frame_reader
from .cam_region import (
    CamEstimationSettings,
    cam_crop_around_face,
    find_persistent_face,
    is_full_screen_cam,
)
from .face_detection import FaceBox, FaceDetector
from .overlay_snapping import median_frame, snap_to_overlay_edges
from .scene_cuts import SceneCutDetector

ProgressCallback = Callable[[float, str], None]


@dataclass
class FrameObservation:
    timestamp_seconds: float
    faces: list[FaceBox] = field(default_factory=list)
    # Small grayscale copy of the frame, used to find the overlay's borders.
    thumbnail: np.ndarray | None = None


@dataclass(frozen=True)
class AnalysisSettings:
    sampling_interval_seconds: float = 0.25
    thumbnail_width: int = 640
    # The main face must move this far (fraction of the frame) to count as a cam move...
    face_jump_distance: float = 0.15
    # ...and stay at its new place for this many consecutive samples.
    face_jump_confirmation_samples: int = 4
    # Neighbouring scenes whose cam crops overlap this much are merged.
    merge_overlap: float = 0.6
    cam: CamEstimationSettings = CamEstimationSettings()


class SceneAnalyzer:
    def __init__(self, face_detector: FaceDetector, settings: AnalysisSettings | None = None):
        self._face_detector = face_detector
        self._settings = settings or AnalysisSettings()

    def analyze(
        self, video_path: Path, source: SourceVideo, layout: VerticalLayout, report_progress: ProgressCallback
    ) -> list[Scene]:
        observations, histogram_cuts = self._observe(video_path, source, report_progress)
        report_progress(0.9, "Découpage en scènes")
        boundaries = sorted({0.0, *histogram_cuts, *self._face_jump_cuts(observations)})
        scenes = [
            self._build_scene(start, end, observations, source, layout)
            for start, end in zip(boundaries, [*boundaries[1:], source.duration_seconds], strict=True)
            if end > start
        ]
        return normalize_timeline(self._merge_similar(scenes), source.duration_seconds)

    def _observe(
        self, video_path: Path, source: SourceVideo, report_progress: ProgressCallback
    ) -> tuple[list[FrameObservation], list[float]]:
        cut_detector = SceneCutDetector()
        observations: list[FrameObservation] = []
        with open_frame_reader(video_path) as reader:
            for frame in reader.sample(source.duration_seconds, self._settings.sampling_interval_seconds):
                cut_detector.add_frame(frame)
                faces = self._face_detector.detect(frame.image_bgr)
                thumbnail = _grayscale_thumbnail(frame.image_bgr, self._settings.thumbnail_width)
                observations.append(FrameObservation(frame.timestamp_seconds, faces, thumbnail))
                progress = 0.9 * frame.timestamp_seconds / source.duration_seconds
                report_progress(progress, "Recherche de la cam")
        return observations, cut_detector.cut_timestamps

    def _face_jump_cuts(self, observations: list[FrameObservation]) -> list[float]:
        """Timestamps where the main face settles somewhere else (the cam was moved)."""
        cuts: list[float] = []
        anchor: FaceBox | None = None
        candidate_run: list[FrameObservation] = []
        for observation in observations:
            main_face = _main_face(observation.faces)
            if main_face is None:
                continue
            if anchor is None:
                anchor = main_face
                continue
            if _distance(anchor, main_face) < self._settings.face_jump_distance:
                candidate_run = []
                continue
            candidate_run.append(observation)
            if len(candidate_run) >= self._settings.face_jump_confirmation_samples:
                cuts.append(candidate_run[0].timestamp_seconds)
                anchor = _main_face(candidate_run[-1].faces)
                candidate_run = []
        return cuts

    def _build_scene(
        self,
        start: float,
        end: float,
        observations: list[FrameObservation],
        source: SourceVideo,
        layout: VerticalLayout,
    ) -> Scene:
        scene_observations = [
            observation for observation in observations if start <= observation.timestamp_seconds < end
        ]
        faces_per_frame = [observation.faces for observation in scene_observations]
        cam_face = find_persistent_face(faces_per_frame, self._settings.cam.minimum_presence)
        if cam_face is None:
            return Scene(
                start_seconds=start,
                end_seconds=end,
                layout=SceneLayout.SINGLE,
                game_crop=centered_game_crop(source, layout, SceneLayout.SINGLE),
            )
        if is_full_screen_cam(cam_face, self._settings.cam):
            return Scene(
                start_seconds=start,
                end_seconds=end,
                layout=SceneLayout.SINGLE,
                game_crop=_single_crop_centered_on(cam_face, source, layout),
            )
        return Scene(
            start_seconds=start,
            end_seconds=end,
            layout=SceneLayout.SPLIT,
            cam_crop=self._frame_cam(cam_face, scene_observations, source, layout),
            game_crop=centered_game_crop(source, layout, SceneLayout.SPLIT),
        )

    def _frame_cam(
        self,
        cam_face: FaceBox,
        scene_observations: list[FrameObservation],
        source: SourceVideo,
        layout: VerticalLayout,
    ) -> NormalizedRect:
        cam_aspect_ratio = layout.cam_slot.aspect_ratio
        estimate = cam_crop_around_face(cam_face, cam_aspect_ratio, source.aspect_ratio, self._settings.cam)
        static_frame = median_frame(
            [observation.thumbnail for observation in scene_observations if observation.thumbnail is not None]
        )
        overlay = snap_to_overlay_edges(estimate, static_frame) if static_frame is not None else None
        if overlay is None:
            return estimate
        return fit_aspect_ratio(overlay, cam_aspect_ratio, source.aspect_ratio)

    def _merge_similar(self, scenes: list[Scene]) -> list[Scene]:
        merged: list[Scene] = []
        for scene in scenes:
            if merged and _same_framing(merged[-1], scene, self._settings.merge_overlap):
                merged[-1] = merged[-1].model_copy(update={"end_seconds": scene.end_seconds})
            else:
                merged.append(scene)
        return merged


def _grayscale_thumbnail(image_bgr: np.ndarray, width: int) -> np.ndarray:
    height = round(image_bgr.shape[0] * width / image_bgr.shape[1])
    small = cv2.resize(image_bgr, (width, height), interpolation=cv2.INTER_AREA)
    return cv2.cvtColor(small, cv2.COLOR_BGR2GRAY)


def _main_face(faces: list[FaceBox]) -> FaceBox | None:
    return max(faces, key=lambda face: face.width * face.score, default=None)


def _distance(first: FaceBox, second: FaceBox) -> float:
    return ((first.center_x - second.center_x) ** 2 + (first.center_y - second.center_y) ** 2) ** 0.5


def _single_crop_centered_on(face: FaceBox, source: SourceVideo, layout: VerticalLayout) -> NormalizedRect:
    full_frame = NormalizedRect(x=0, y=0, width=1, height=1)
    crop = fit_aspect_ratio(full_frame, layout.single_slot.aspect_ratio, source.aspect_ratio)
    return NormalizedRect.centered(face.center_x, crop.center_y, crop.width, crop.height)


def _same_framing(first: Scene, second: Scene, minimum_overlap: float) -> bool:
    if first.layout is not second.layout:
        return False
    first_rect = first.cam_crop or first.game_crop
    second_rect = second.cam_crop or second.game_crop
    return first_rect.intersection_over_union(second_rect) >= minimum_overlap
