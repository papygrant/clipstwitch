"""Rules that keep a list of scenes a valid timeline: sorted, contiguous, covering the video."""

from .geometry import NormalizedRect, fit_aspect_ratio
from .layout import VerticalLayout
from .project import Scene, SceneLayout, SourceVideo

MINIMUM_SCENE_SECONDS = 0.2


def normalize_timeline(scenes: list[Scene], duration_seconds: float) -> list[Scene]:
    """Sort scenes and close gaps so that they cover [0, duration] without overlapping."""
    ordered = sorted(scenes, key=lambda scene: scene.start_seconds)
    ordered = [scene for scene in ordered if scene.start_seconds < duration_seconds]
    normalized: list[Scene] = []
    for index, scene in enumerate(ordered):
        start = 0.0 if index == 0 else normalized[-1].end_seconds
        is_last = index == len(ordered) - 1
        end = duration_seconds if is_last else max(ordered[index + 1].start_seconds, start)
        if end - start < MINIMUM_SCENE_SECONDS and normalized:
            normalized[-1] = normalized[-1].model_copy(update={"end_seconds": end})
            continue
        normalized.append(scene.model_copy(update={"start_seconds": start, "end_seconds": end}))
    return normalized


def centered_game_crop(
    source: SourceVideo, layout: VerticalLayout, scene_layout: SceneLayout
) -> NormalizedRect:
    """The default game crop: the center of the frame, at the aspect ratio of its slot."""
    slot = layout.single_slot if scene_layout is SceneLayout.SINGLE else layout.game_slot
    full_frame = NormalizedRect(x=0, y=0, width=1, height=1)
    return fit_aspect_ratio(full_frame, slot.aspect_ratio, source.aspect_ratio)


def whole_video_scene(source: SourceVideo, layout: VerticalLayout) -> Scene:
    """A single scene without cam, used before any analysis has run."""
    return Scene(
        start_seconds=0,
        end_seconds=source.duration_seconds,
        layout=SceneLayout.SINGLE,
        game_crop=centered_game_crop(source, layout, SceneLayout.SINGLE),
    )
