import pytest

from clipstwitch.analysis.scene_analyzer import SceneAnalyzer
from clipstwitch.domain.layout import CLASSIC_LAYOUT
from clipstwitch.domain.project import SceneLayout
from clipstwitch.media.probe import probe_video

from .fakes import BrightSquareFaceDetector


def test_a_cam_that_moves_splits_the_video_into_two_framed_scenes(moving_square_video):
    source = probe_video(moving_square_video)

    scenes = SceneAnalyzer(BrightSquareFaceDetector()).analyze(
        moving_square_video, source, CLASSIC_LAYOUT, report_progress=lambda *_: None
    )

    assert len(scenes) == 2
    assert scenes[0].start_seconds == 0 and scenes[-1].end_seconds == pytest.approx(source.duration_seconds)
    assert scenes[0].end_seconds == pytest.approx(2.0, abs=0.3)
    first_cam, second_cam = scenes[0].cam_crop, scenes[1].cam_crop
    assert all(scene.layout is SceneLayout.SPLIT for scene in scenes)
    assert first_cam.center_x < 0.5 < second_cam.center_x
    assert first_cam.center_y > 0.5 > second_cam.center_y
