from clipstwitch.domain.geometry import NormalizedRect
from clipstwitch.domain.layout import CLASSIC_LAYOUT
from clipstwitch.domain.project import Scene, SceneLayout, SourceVideo
from clipstwitch.rendering.filter_graph import OverlayInputs, build_filter_graph

SOURCE = SourceVideo(
    filename="clip.mp4", duration_seconds=10, width=1920, height=1080, frame_rate=30, has_audio=True
)
FULL = NormalizedRect(x=0, y=0, width=1, height=1)


def test_each_scene_is_trimmed_composed_then_concatenated_under_banner_and_subtitles():
    scenes = [
        Scene(
            start_seconds=0,
            end_seconds=4,
            layout=SceneLayout.SPLIT,
            cam_crop=NormalizedRect(x=0, y=0.7, width=0.25, height=0.25),
            game_crop=FULL,
        ),
        Scene(start_seconds=4, end_seconds=10, layout=SceneLayout.SINGLE, game_crop=FULL),
    ]
    overlays = OverlayInputs(banner_label="1:v", subtitles_filename="subtitles.ass", fonts_dirname="fonts")

    graph = build_filter_graph(scenes, SOURCE, CLASSIC_LAYOUT, overlays)

    assert "trim=start=0.000:end=4.000" in graph
    assert "trim=start=4.000:end=10.000" in graph
    assert "crop=480:270:0:756" in graph  # the cam, in source pixels
    assert f"scale={CLASSIC_LAYOUT.cam_slot.width}:{CLASSIC_LAYOUT.cam_slot.height}" in graph
    assert "[scene0][scene1]concat=n=2" in graph
    assert f"overlay=0:{CLASSIC_LAYOUT.banner_slot.y}" in graph
    assert "ass=subtitles.ass:fontsdir=fonts" in graph
