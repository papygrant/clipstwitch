import pytest

from clipstwitch.domain.effects import (
    ColorFilter,
    ColorFilterEffect,
    DramaticEffect,
    FadeEffect,
    FadeMode,
    FreezeFrameEffect,
    InstantReplayEffect,
    SceneTransitionEffect,
    SpeedEffect,
    TransitionStyle,
    ZoomEffect,
    ZoomMotion,
    expand_effects,
    normalize_effects,
)
from clipstwitch.domain.geometry import NormalizedRect
from clipstwitch.domain.layout import CLASSIC_LAYOUT
from clipstwitch.domain.playback_timeline import (
    REWIND_SECONDS,
    FreezeSegment,
    PlaySegment,
    RewindSegment,
    output_duration,
    playback_segments,
)
from clipstwitch.domain.project import Scene, SceneLayout, SourceVideo
from clipstwitch.domain.scene_transitions import scene_transitions
from clipstwitch.rendering.effects.screen_effects import FADE_WEIGHTS
from clipstwitch.rendering.filter_graph import OverlayInputs, build_filter_graph

SOURCE = SourceVideo(
    filename="clip.mp4", duration_seconds=10, width=1920, height=1080, frame_rate=30, has_audio=True
)
GAME = NormalizedRect(x=0.2, y=0, width=0.3, height=1)


def scenes_cut_at(*cuts: float) -> list[Scene]:
    bounds = [0, *cuts, 10]
    return [
        Scene(start_seconds=start, end_seconds=end, layout=SceneLayout.SINGLE, game_crop=GAME)
        for start, end in zip(bounds, bounds[1:], strict=False)
    ]


def describe(segments):
    described = []
    for segment in segments:
        if isinstance(segment, PlaySegment):
            described.append(("play", segment.start_seconds, segment.end_seconds, segment.factor))
        elif isinstance(segment, FreezeSegment):
            described.append(("freeze", segment.at_seconds, segment.effect.duration_seconds))
        else:
            assert isinstance(segment, RewindSegment)
            described.append(("rewind", segment.replay.start_seconds, segment.replay.end_seconds))
    return described


# --- fades -----------------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("mode", "expected"),
    [
        (FadeMode.DIP, "max(0,1-abs(2*T/2.000-1))"),
        (FadeMode.FADE_IN, "max(0,1-T/2.000)"),
        (FadeMode.FADE_OUT, "min(1,T/2.000)"),
    ],
)
def test_each_fade_mode_has_its_own_curve(mode, expected):
    assert FADE_WEIGHTS[mode]("2.000") == expected


def test_an_old_fade_without_mode_is_a_dip():
    assert FadeEffect.model_validate({"start_seconds": 1, "duration_seconds": 1}).mode is FadeMode.DIP


# --- playback timeline -----------------------------------------------------------------------


def test_a_freeze_frame_pauses_the_video_and_makes_it_longer():
    effects = [FreezeFrameEffect(start_seconds=4, duration_seconds=1.5)]

    assert describe(playback_segments(effects, 10)) == [
        ("play", 0, 4, 1),
        ("freeze", 4, 1.5),
        ("play", 4, 10, 1),
    ]
    assert output_duration(effects, 10) == pytest.approx(11.5)


def test_an_instant_replay_rewinds_then_plays_the_moment_again_slowed_down():
    effects = [InstantReplayEffect(start_seconds=3, duration_seconds=2, replay_speed=0.5)]

    assert describe(playback_segments(effects, 10)) == [
        ("play", 0, 5, 1),
        ("rewind", 3, 5),
        ("play", 3, 5, 0.5),
        ("play", 5, 10, 1),
    ]
    assert output_duration(effects, 10) == pytest.approx(10 + REWIND_SECONDS + 4)


def test_time_effects_combine_with_slow_motion():
    effects = [
        SpeedEffect(start_seconds=2, duration_seconds=4, factor=0.5),
        FreezeFrameEffect(start_seconds=3, duration_seconds=1),
        InstantReplayEffect(start_seconds=7, duration_seconds=1, show_rewind=False, replay_speed=1),
    ]

    assert describe(playback_segments(effects, 10)) == [
        ("play", 0, 2, 1),
        ("play", 2, 3, 0.5),
        ("freeze", 3, 1),
        ("play", 3, 6, 0.5),
        ("play", 6, 8, 1),
        ("play", 7, 8, 1),
        ("play", 8, 10, 1),
    ]


def test_a_freeze_frame_keeps_its_length_at_the_end_of_the_video():
    effects = normalize_effects([FreezeFrameEffect(start_seconds=9.8, duration_seconds=2)], 10)

    assert effects[0].duration_seconds == 2


# --- dramatic moment -------------------------------------------------------------------------


def test_a_dramatic_moment_is_a_slow_zoom_a_colour_filter_and_slow_motion():
    dramatic = DramaticEffect(start_seconds=2, duration_seconds=3, speed_factor=0.5, zoom_factor=1.3)

    expanded = expand_effects([dramatic])

    assert [type(effect) for effect in expanded] == [ZoomEffect, ColorFilterEffect, SpeedEffect]
    assert all((e.start_seconds, e.duration_seconds) == (2, 3) for e in expanded)
    zoom, color, speed = expanded
    assert zoom.motion is ZoomMotion.PROGRESSIVE
    assert color.color_filter is ColorFilter.BLACK_AND_WHITE
    assert speed.factor == 0.5
    assert output_duration(expanded, 10) == pytest.approx(13)


# --- transitions between scenes ----------------------------------------------------------------


def test_a_transition_goes_on_the_closest_cut_and_never_outlasts_a_scene():
    scenes = scenes_cut_at(4, 4.5)
    effects = [
        SceneTransitionEffect(start_seconds=3.6, duration_seconds=0.8, style=TransitionStyle.SLIDE_LEFT),
        SceneTransitionEffect(start_seconds=7, duration_seconds=1),  # no cut inside: ignored
    ]

    transitions = scene_transitions(effects, scenes)

    assert list(transitions) == [0]
    assert transitions[0].style is TransitionStyle.SLIDE_LEFT
    assert transitions[0].duration_seconds == pytest.approx(0.5)  # the next scene lasts 0.5 s


def test_scenes_overlap_with_xfade_and_the_video_keeps_its_length():
    effects = [SceneTransitionEffect(start_seconds=3.5, duration_seconds=1, style=TransitionStyle.CROSSFADE)]

    graph = build_filter_graph(scenes_cut_at(4), SOURCE, CLASSIC_LAYOUT, OverlayInputs(), effects)

    assert "trim=start=0.000:end=4.500" in graph.text
    assert "trim=start=3.500:end=10.000" in graph.text
    assert "xfade=transition=fade:duration=1.000:offset=3.500" in graph.text
    assert graph.duration_seconds == pytest.approx(10)


def test_the_export_holds_rewinds_and_replays():
    effects = [
        FreezeFrameEffect(start_seconds=2, duration_seconds=1, zoom_factor=1.5),
        InstantReplayEffect(start_seconds=5, duration_seconds=2, show_label=False),
    ]

    graph = build_filter_graph(scenes_cut_at(), SOURCE, CLASSIC_LAYOUT, OverlayInputs(), effects)

    assert "tpad=stop_mode=clone:stop_duration=1.000" in graph.text
    assert ",reverse," in graph.text and "areverse" in graph.text
    assert graph.duration_seconds == pytest.approx(10 + 1 + REWIND_SECONDS + 4)
