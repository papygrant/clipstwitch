"""Writes subtitle cues as an ASS file, rendered by FFmpeg's libass with our own fonts."""

from ..domain.layout import VerticalLayout
from ..domain.project import SubtitleCue, SubtitleStyle

_STYLE_NAME = "Clip"
# libass sizes text by its line height (ascent + descent) while the editor preview, like CSS,
# sizes it by its em square. For Inter the line is 1.21 em: scale up so both look the same.
_FONT_LINE_HEIGHT_RATIO = 1.21


def build_ass_document(
    cues: list[SubtitleCue], style: SubtitleStyle, layout: VerticalLayout, time_offset_seconds: float = 0.0
) -> str:
    center_x = layout.canvas_width // 2
    center_y = layout.subtitle_center_y + style.vertical_offset
    font_size = round(style.font_size * _FONT_LINE_HEIGHT_RATIO)
    text_color = to_ass_color(style.text_color)
    outline_color = to_ass_color(style.outline_color)
    lines = [
        "[Script Info]",
        "ScriptType: v4.00+",
        f"PlayResX: {layout.canvas_width}",
        f"PlayResY: {layout.canvas_height}",
        "WrapStyle: 0",
        "ScaledBorderAndShadow: yes",
        "",
        "[V4+ Styles]",
        "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, "
        "Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, "
        "Shadow, Alignment, MarginL, MarginR, MarginV, Encoding",
        f"Style: {_STYLE_NAME},{style.font_family},{font_size},{text_color},{text_color},{outline_color},"
        "&H80000000,"
        f"0,0,0,0,100,100,0,0,1,{style.outline_width},2,5,80,160,0,1",
        "",
        "[Events]",
        "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text",
    ]
    for cue in sorted(cues, key=lambda cue: cue.start_seconds):
        start = max(cue.start_seconds - time_offset_seconds, 0)
        end = cue.end_seconds - time_offset_seconds
        if end <= 0 or not cue.text.strip():
            continue
        text = cue.text.upper() if style.uppercase else cue.text
        lines.append(
            f"Dialogue: 0,{to_ass_time(start)},{to_ass_time(end)},{_STYLE_NAME},,0,0,0,,"
            f"{{\\pos({center_x},{center_y})}}{_escape_text(text)}"
        )
    return "\n".join(lines) + "\n"


def to_ass_color(hex_color: str) -> str:
    """'#RRGGBB' -> '&H00BBGGRR' (ASS stores colors as alpha, blue, green, red)."""
    red, green, blue = hex_color.lstrip("#")[0:2], hex_color.lstrip("#")[2:4], hex_color.lstrip("#")[4:6]
    return f"&H00{blue}{green}{red}".upper()


def to_ass_time(seconds: float) -> str:
    centiseconds = round(seconds * 100)
    hours, centiseconds = divmod(centiseconds, 360_000)
    minutes, centiseconds = divmod(centiseconds, 6_000)
    secs, centiseconds = divmod(centiseconds, 100)
    return f"{hours}:{minutes:02d}:{secs:02d}.{centiseconds:02d}"


def _escape_text(text: str) -> str:
    return text.replace("\\", "\\\\").replace("{", "(").replace("}", ")").replace("\n", "\\N")
