from clipstwitch.domain.geometry import NormalizedRect
from clipstwitch.domain.layout import CLASSIC_LAYOUT
from clipstwitch.domain.project import Scene, SceneLayout, SourceVideo
from clipstwitch.rendering.filter_graph import OverlayImage, OverlayInputs, build_filter_graph

SOURCE = SourceVideo(
    filename="clip.mp4", duration_seconds=10, width=1920, height=1080, frame_rate=30, has_audio=True
)
FULL = NormalizedRect(x=0, y=0, width=1, height=1)


def test_each_scene_is_trimmed_composed_then_concatenated_under_the_banner():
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
    overlays = OverlayInputs(images=[OverlayImage("overlay.png")])

    graph = build_filter_graph(scenes, SOURCE, CLASSIC_LAYOUT, overlays).text

    assert "trim=start=0.000:end=4.000" in graph
    assert "trim=start=4.000:end=10.000" in graph
    # The cam crop is used as drawn (480x270 pixels): wider than its slot, it fills its width,
    # is centred, and the slot is black above and below it.
    cam_slot = CLASSIC_LAYOUT.cam_slot
    assert "crop=480:270:0:756" in graph
    assert f"scale={cam_slot.width}:608" in graph
    assert f"overlay={cam_slot.x}:{cam_slot.y + (cam_slot.height - 608) // 2}" in graph
    assert (
        f"drawbox=x={cam_slot.x}:y={cam_slot.y}:w={cam_slot.width}:h={cam_slot.height}:color=black" in graph
    )
    assert "[scene0][scene1]concat=n=2" in graph
    assert "[composed][1:v]overlay=0:0:shortest=1[dressed0]" in graph


def test_an_extra_capture_is_cropped_and_placed_with_its_border():
    from clipstwitch.domain.extra_captures import EXTRA_CAPTURE_BORDER_PX, extra_capture_placement
    from clipstwitch.domain.project import ExtraCapture

    capture = ExtraCapture(
        source_crop=NormalizedRect(x=0.8, y=0, width=0.2, height=0.2), center_x=0.5, center_y=0.5, width=0.4
    )
    scenes = [
        Scene(
            start_seconds=0,
            end_seconds=10,
            layout=SceneLayout.SINGLE,
            game_crop=FULL,
            extra_captures=[capture],
        )
    ]

    graph = build_filter_graph(scenes, SOURCE, CLASSIC_LAYOUT, OverlayInputs()).text

    placement = extra_capture_placement(capture, SOURCE, CLASSIC_LAYOUT)
    assert placement.width == 432  # 40 % of 1080
    assert placement.height == 244  # the 16:9 crop keeps its proportions (432 / 1.777, even)
    assert "crop=384:216:1536:0" in graph
    assert f"scale={placement.width}:{placement.height},pad=" in graph
    border = EXTRA_CAPTURE_BORDER_PX
    assert f"overlay={placement.x - border}:{placement.y - border}" in graph
    assert "split=3" in graph  # background, game, extra capture


def test_an_extra_capture_stays_inside_the_video():
    from clipstwitch.domain.extra_captures import extra_capture_placement
    from clipstwitch.domain.project import ExtraCapture

    capture = ExtraCapture(source_crop=FULL, center_x=1, center_y=0, width=0.5)

    placement = extra_capture_placement(capture, SOURCE, CLASSIC_LAYOUT)

    assert placement.x + placement.width == CLASSIC_LAYOUT.canvas_width
    assert placement.y == 0


def test_music_is_looped_ducked_under_the_voice_then_the_loudness_evened_out():
    from pathlib import Path

    from clipstwitch.domain.project import AudioSettings
    from clipstwitch.rendering.effects.audio_effects import AudioSources

    scenes = [Scene(start_seconds=0, end_seconds=10, layout=SceneLayout.SINGLE, game_crop=FULL)]
    audio = AudioSources(
        settings=AudioSettings(music_media_id="m1", music_volume=0.3), music_path=Path("music.mp3")
    )

    graph = build_filter_graph(scenes, SOURCE, CLASSIC_LAYOUT, OverlayInputs(), audio=audio)

    assert graph.inputs[-1].options == ("-stream_loop", "-1")
    assert "volume=0.30" in graph.text
    assert "sidechaincompress" in graph.text
    assert "loudnorm=I=-14" in graph.text
    assert graph.audio_label == "audio_out"


def test_without_music_nor_normalization_the_clip_sound_is_used_as_is():
    from clipstwitch.domain.project import AudioSettings
    from clipstwitch.rendering.effects.audio_effects import AudioSources

    scenes = [Scene(start_seconds=0, end_seconds=10, layout=SceneLayout.SINGLE, game_crop=FULL)]
    audio = AudioSources(settings=AudioSettings(normalize_loudness=False))

    graph = build_filter_graph(scenes, SOURCE, CLASSIC_LAYOUT, OverlayInputs(), audio=audio).text

    assert "loudnorm" not in graph
    assert "sidechaincompress" not in graph
