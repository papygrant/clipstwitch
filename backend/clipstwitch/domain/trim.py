"""Applies the clip trim: only the chosen part of the source is exported.

The scenes and the effects are stored in source time. For the export, they are cut to the trimmed
part and shifted so that the exported video starts at 0; the source itself is read from the trim
start (FFmpeg ``-ss``), so every later stage simply works on a shorter video.
"""

from dataclasses import dataclass

from .effects import Effect, normalize_effects
from .project import Project, Scene
from .scene_timeline import normalize_timeline


@dataclass(frozen=True)
class TrimmedTimeline:
    # Where the exported part starts in the source, and how long it lasts.
    start_seconds: float
    duration_seconds: float
    # Scenes and effects in the time of the trimmed video (0 = trim start).
    scenes: list[Scene]
    effects: list[Effect]


def trimmed_timeline(project: Project) -> TrimmedTimeline:
    source_duration = project.source.duration_seconds
    start, end = project.trim.bounds(source_duration)
    duration = end - start
    scenes = normalize_timeline(project.scenes, source_duration)
    effects = normalize_effects(project.effects, source_duration)
    return TrimmedTimeline(
        start_seconds=start,
        duration_seconds=duration,
        scenes=normalize_timeline(_shift_scenes(scenes, start, end), duration),
        effects=normalize_effects(_shift_effects(effects, start, end), duration),
    )


def _shift_scenes(scenes: list[Scene], start: float, end: float) -> list[Scene]:
    kept = [scene for scene in scenes if scene.end_seconds > start and scene.start_seconds < end]
    return [
        scene.model_copy(
            update={
                "start_seconds": max(scene.start_seconds, start) - start,
                "end_seconds": min(scene.end_seconds, end) - start,
            }
        )
        for scene in kept
    ]


def _shift_effects(effects: list[Effect], start: float, end: float) -> list[Effect]:
    shifted: list[Effect] = []
    for effect in effects:
        if not effect.occupies_source_time:
            # A freeze frame stays whole, as long as its moment is exported.
            if start <= effect.start_seconds < end:
                shifted.append(effect.model_copy(update={"start_seconds": effect.start_seconds - start}))
            continue
        visible_start = max(effect.start_seconds, start)
        visible_end = min(effect.end_seconds, end)
        if visible_end - visible_start <= 0.05:
            continue
        shifted.append(
            effect.model_copy(
                update={
                    "start_seconds": visible_start - start,
                    "duration_seconds": visible_end - visible_start,
                }
            )
        )
    return shifted
