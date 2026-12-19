"""Turns the faces seen during a scene into a crop rectangle around the cam."""

from dataclasses import dataclass
from statistics import median

from ..domain.geometry import NormalizedRect
from .face_detection import FaceBox


@dataclass(frozen=True)
class CamEstimationSettings:
    # Width of a face relative to the width of its webcam image (head-and-shoulders framing).
    face_to_cam_width_ratio: float = 0.22
    # Where the face center sits in the cam image, from the top (0.4 = slightly above middle).
    face_vertical_position: float = 0.42
    # A face wider than this fraction of the frame means the cam fills the screen.
    full_screen_face_width: float = 0.11
    # A face must appear in this share of a scene's frames to be the streamer's cam
    # (faces inside the game move around and appear only briefly).
    minimum_presence: float = 0.35


def find_persistent_face(faces_per_frame: list[list[FaceBox]], minimum_presence: float) -> FaceBox | None:
    """Group faces seen at the same place across frames and return the most persistent one."""
    clusters: list[list[FaceBox]] = []
    for faces in faces_per_frame:
        for face in faces:
            cluster = next((cluster for cluster in clusters if _same_place(cluster[0], face)), None)
            if cluster is None:
                clusters.append([face])
            else:
                cluster.append(face)
    if not clusters or not faces_per_frame:
        return None
    best_cluster = max(clusters, key=lambda cluster: (len(cluster), sum(face.score for face in cluster)))
    if len(best_cluster) / len(faces_per_frame) < minimum_presence:
        return None
    return _median_box(best_cluster)


def cam_crop_around_face(
    face: FaceBox, cam_aspect_ratio: float, source_aspect_ratio: float, settings: CamEstimationSettings
) -> NormalizedRect:
    """The crop that frames a webcam image around the face, at the cam slot's aspect ratio."""
    width = face.width / settings.face_to_cam_width_ratio
    height = width * source_aspect_ratio / cam_aspect_ratio
    center_y = face.center_y + (0.5 - settings.face_vertical_position) * height
    if height > 1:
        height = 1.0
        width = height * cam_aspect_ratio / source_aspect_ratio
    return NormalizedRect.centered(face.center_x, center_y, width, height)


def is_full_screen_cam(face: FaceBox, settings: CamEstimationSettings) -> bool:
    return face.width >= settings.full_screen_face_width


def _same_place(reference: FaceBox, candidate: FaceBox) -> bool:
    distance_x = abs(reference.center_x - candidate.center_x)
    distance_y = abs(reference.center_y - candidate.center_y)
    tolerance = max(reference.width, candidate.width)
    return distance_x < tolerance and distance_y < tolerance * 1.8


def _median_box(faces: list[FaceBox]) -> FaceBox:
    return FaceBox(
        x=median(face.x for face in faces),
        y=median(face.y for face in faces),
        width=median(face.width for face in faces),
        height=median(face.height for face in faces),
        score=median(face.score for face in faces),
    )
