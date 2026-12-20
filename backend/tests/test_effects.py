import pytest

from clipstwitch.domain.effects import (
    FlashEffect,
    SpeedEffect,
    ZapEffect,
    normalize_effects,
    speed_segments,
)
from clipstwitch.domain.geometry import NormalizedRect
from clipstwitch.domain.layout import CLASSIC_LAYOUT
from clipstwitch.domain.playback_timeline import output_duration
from clipstwitch.domain.project import Scene, SceneLayout, SourceVideo
from clipstwitch.rendering.effects.playback_timeline import atempo_chain
from clipstwitch.rendering.filter_graph import OverlayInputs, build_filter_graph

SOURCE = SourceVideo(
    filename="clip.mp4", duration_seconds=10, width=1920, height=1080, frame_rate=30, has_audio=True
)
WHOLE_VIDEO = [
    Scene(
        start_seconds=0,
        end_seconds=10,
        layout=SceneLayout.SINGLE,
        game_crop=NormalizedRect(x=0.2, y=0, width=0.3, height=1),
    )
]


def test_effects_are_sorted_and_kept_inside_the_video():
    effects = [
        FlashEffect(start_seconds=9.5, duration_seconds=2),
        ZapEffect(start_seconds=0, duration_seconds=0.7),
        FlashEffect(start_seconds=12, duration_seconds=1),
    ]

    kept = normalize_effects(effects, duration_seconds=10)

    assert [type(effect) for effect in kept] == [ZapEffect, FlashEffect]
    assert kept[1].end_seconds == pytest.approx(10)


def test_speed_effects_cut_the_timeline_into_segments():
    effects = [
        SpeedEffect(start_seconds=2, duration_seconds=2, factor=0.5),
        SpeedEffect(start_seconds=3, duration_seconds=3, factor=2),  # overlaps: starts after the first
    ]

    segments = speed_segments(effects, duration_seconds=10)

    assert [(s.start_seconds, s.end_seconds, s.factor) for s in segments] == [
        (0, 2, 1),
        (2, 4, 0.5),
        (4, 6, 2),
        (6, 10, 1),
    ]
    assert output_duration(effects, 10) == pytest.approx(2 + 4 + 1 + 4)


def test_atempo_steps_stay_within_ffmpeg_limits():
    assert atempo_chain(0.25) == "atempo=0.5000,atempo=0.5000"
    assert atempo_chain(4) == "atempo=2.0000,atempo=2.0000"
    assert atempo_chain(1.5) == "atempo=1.5000"


def test_an_effect_only_changes_its_time_window():
    graph = build_filter_graph(
        WHOLE_VIDEO,
        SOURCE,
        CLASSIC_LAYOUT,
        OverlayInputs(),
        [FlashEffect(start_seconds=2, duration_seconds=0.5)],
    )

    assert "trim=end=2.000" in graph.text
    assert "trim=start=2.000:end=2.500" in graph.text
    assert "trim=start=2.500" in graph.text
    assert "blend=all_expr=" in graph.text
    assert graph.duration_seconds == pytest.approx(10)


def test_slow_motion_lengthens_the_export():
    graph = build_filter_graph(
        WHOLE_VIDEO,
        SOURCE,
        CLASSIC_LAYOUT,
        OverlayInputs(),
        [SpeedEffect(start_seconds=0, duration_seconds=2, factor=0.5)],
    )

    assert "setpts=(PTS-STARTPTS)/0.5000" in graph.text
    assert "atempo=0.5000" in graph.text
    assert graph.audio_label == "audio_out"
    assert graph.duration_seconds == pytest.approx(12)
