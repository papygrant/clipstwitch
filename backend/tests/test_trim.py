from datetime import UTC, datetime
from pathlib import Path

from clipstwitch.domain.effects import FlashEffect, FreezeFrameEffect, ZoomEffect
from clipstwitch.domain.geometry import NormalizedRect
from clipstwitch.domain.project import ClipTrim, Project, Scene, SceneLayout
from clipstwitch.domain.trim import trimmed_timeline

from .test_filter_graph import FULL, SOURCE

CAM = NormalizedRect(x=0, y=0, width=0.3, height=0.3)


def make_project(trim: ClipTrim, effects=None) -> Project:
    return Project(
        name="clip",
        created_at=datetime(2026, 1, 1, tzinfo=UTC),
        source=SOURCE,
        source_path=Path("clip.mp4"),
        scenes=[
            Scene(start_seconds=0, end_seconds=4, layout=SceneLayout.SPLIT, cam_crop=CAM, game_crop=FULL),
            Scene(start_seconds=4, end_seconds=10, layout=SceneLayout.SINGLE, game_crop=FULL),
        ],
        effects=effects or [],
        trim=trim,
    )


def test_without_trim_the_whole_video_is_exported():
    timeline = trimmed_timeline(make_project(ClipTrim()))

    assert timeline.start_seconds == 0
    assert timeline.duration_seconds == 10
    assert [(scene.start_seconds, scene.end_seconds) for scene in timeline.scenes] == [(0, 4), (4, 10)]


def test_scenes_are_cut_to_the_trim_and_shifted_to_start_at_zero():
    timeline = trimmed_timeline(make_project(ClipTrim(start_seconds=2.5, end_seconds=8)))

    assert timeline.start_seconds == 2.5
    assert timeline.duration_seconds == 5.5
    assert [(scene.start_seconds, scene.end_seconds) for scene in timeline.scenes] == [(0, 1.5), (1.5, 5.5)]


def test_a_scene_outside_the_trim_is_left_out():
    timeline = trimmed_timeline(make_project(ClipTrim(start_seconds=5)))

    assert len(timeline.scenes) == 1
    assert timeline.scenes[0].layout is SceneLayout.SINGLE


def test_effects_are_cut_to_the_trim_and_shifted():
    effects = [
        FlashEffect(start_seconds=1, duration_seconds=0.5),  # before the trim: dropped
        ZoomEffect(start_seconds=2, duration_seconds=2),  # half inside
    ]
    timeline = trimmed_timeline(make_project(ClipTrim(start_seconds=3), effects))

    assert len(timeline.effects) == 1
    assert timeline.effects[0].start_seconds == 0
    assert timeline.effects[0].duration_seconds == 1


def test_a_freeze_frame_inside_the_trim_keeps_its_whole_pause():
    effects = [
        FreezeFrameEffect(start_seconds=7.5, duration_seconds=2),  # pause longer than what is left
        FreezeFrameEffect(start_seconds=1, duration_seconds=1),  # before the trim: dropped
    ]
    timeline = trimmed_timeline(make_project(ClipTrim(start_seconds=3, end_seconds=8), effects))

    assert [(effect.start_seconds, effect.duration_seconds) for effect in timeline.effects] == [(4.5, 2)]


def test_a_trim_too_short_or_past_the_end_is_kept_valid():
    assert ClipTrim(start_seconds=9.9, end_seconds=10).bounds(10) == (9.5, 10)
    assert ClipTrim(end_seconds=30).bounds(10) == (0, 10)
