from clipstwitch.domain.layout import CLASSIC_LAYOUT
from clipstwitch.domain.project import SubtitleCue, SubtitleStyle
from clipstwitch.rendering.ass_subtitles import build_ass_document, to_ass_color, to_ass_time


def test_colors_and_times_use_ass_conventions():
    assert to_ass_color("#9146FF") == "&H00FF4691"
    assert to_ass_time(3723.456) == "1:02:03.46"


def test_document_positions_uppercased_cues_at_the_layout_subtitle_line():
    style = SubtitleStyle(uppercase=True, vertical_offset=-30)
    document = build_ass_document(
        [SubtitleCue(start_seconds=1, end_seconds=2, text="salut {chat}")], style, CLASSIC_LAYOUT
    )

    expected_y = CLASSIC_LAYOUT.subtitle_center_y - 30
    assert f"{{\\pos(540,{expected_y})}}SALUT (CHAT)" in document
    assert "PlayResY: 1920" in document
