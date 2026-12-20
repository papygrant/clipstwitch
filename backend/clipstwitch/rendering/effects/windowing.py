"""Applies filters to a time window only, leaving the rest of the video untouched.

The video is split in three: before, during and after the window. Only the middle part goes
through the effect's filters, then the parts are joined again. Inside the window, the time
``t`` (or ``T`` in blend expressions) starts at 0: effect formulas are relative to their start.
"""

from collections.abc import Callable

from .context import EffectRenderContext

MINIMUM_SEGMENT_SECONDS = 0.01

# Receives the label of the window's video, returns the label of the processed video.
WindowProcessor = Callable[[str], str]


def apply_in_window(
    context: EffectRenderContext, video_label: str, start: float, end: float, process: WindowProcessor
) -> str:
    graph = context.graph
    has_before = start > MINIMUM_SEGMENT_SECONDS
    has_after = context.duration_seconds - end > MINIMUM_SEGMENT_SECONDS
    parts = [
        name for name, present in (("before", has_before), ("window", True), ("after", has_after)) if present
    ]
    branch_labels = {name: graph.new_label(f"{name}_") for name in parts}
    if len(parts) == 1:
        window_label = video_label
    else:
        outputs = "".join(f"[{branch_labels[name]}]" for name in parts)
        graph.add_chain(f"[{video_label}]split={len(parts)}{outputs}")
        window_label = graph.new_label("window_in")

    segment_labels = []
    if has_before:
        before = graph.new_label("before_out")
        graph.add_chain(f"[{branch_labels['before']}]trim=end={start:.3f},setpts=PTS-STARTPTS[{before}]")
        segment_labels.append(before)
    if len(parts) > 1:
        graph.add_chain(
            f"[{branch_labels['window']}]trim=start={start:.3f}:end={end:.3f},setpts=PTS-STARTPTS[{window_label}]"
        )
    processed = process(window_label)
    window_out = graph.new_label("window_out")
    graph.add_chain(f"[{processed}]format=yuv420p,setsar=1[{window_out}]")
    segment_labels.append(window_out)
    if has_after:
        after = graph.new_label("after_out")
        graph.add_chain(f"[{branch_labels['after']}]trim=start={end:.3f},setpts=PTS-STARTPTS[{after}]")
        segment_labels.append(after)

    if len(segment_labels) == 1:
        return window_out
    joined = graph.new_label("joined")
    inputs = "".join(f"[{label}]" for label in segment_labels)
    graph.add_chain(f"{inputs}concat=n={len(segment_labels)}:v=1:a=0[{joined}]")
    return joined
