import pytest

from clipstwitch.domain.geometry import NormalizedRect
from clipstwitch.domain.project import Scene, SceneLayout
from clipstwitch.domain.scene_timeline import normalize_timeline

GAME_CROP = NormalizedRect(x=0, y=0, width=1, height=1)


def scene(start: float, end: float) -> Scene:
    return Scene(start_seconds=start, end_seconds=end, layout=SceneLayout.SINGLE, game_crop=GAME_CROP)


def test_scenes_are_sorted_and_cover_the_whole_video_without_gaps():
    timeline = normalize_timeline([scene(5, 8), scene(1, 4)], duration_seconds=10)

    assert [(item.start_seconds, item.end_seconds) for item in timeline] == [(0, 5), (5, 10)]


def test_very_short_scenes_are_absorbed_by_the_previous_one():
    timeline = normalize_timeline([scene(0, 3), scene(3, 3.1), scene(3.1, 6)], duration_seconds=6)

    assert [(item.start_seconds, item.end_seconds) for item in timeline] == [(0, 3.1), (3.1, 6)]


def test_split_scene_requires_a_cam_crop():
    with pytest.raises(ValueError):
        Scene(start_seconds=0, end_seconds=1, layout=SceneLayout.SPLIT, game_crop=GAME_CROP)
