"""Joins the composed scenes, with a crossfade or a slide where a transition is placed.

Each scene is first extended by half a transition on the sides that have one (see
``domain.scene_transitions``); the ``xfade`` filter then overlaps the two halves, so the joined
video keeps the length of the source.
"""

from ...domain.effects import TransitionStyle
from ...domain.scene_transitions import SceneTransition
from ..graph_builder import FilterGraphBuilder

XFADE_TRANSITIONS: dict[TransitionStyle, str] = {
    TransitionStyle.CROSSFADE: "fade",
    TransitionStyle.SLIDE_LEFT: "slideleft",
    TransitionStyle.SLIDE_RIGHT: "slideright",
    TransitionStyle.SLIDE_UP: "slideup",
    TransitionStyle.SLIDE_DOWN: "slidedown",
}


def scene_extensions(
    index: int, scene_count: int, transitions: dict[int, SceneTransition]
) -> tuple[float, float]:
    """How much earlier scene ``index`` starts and how much later it ends, for its transitions."""
    before = transitions[index - 1].half_seconds if index > 0 and index - 1 in transitions else 0.0
    after = transitions[index].half_seconds if index < scene_count - 1 and index in transitions else 0.0
    return before, after


def join_scenes(
    graph: FilterGraphBuilder,
    scene_labels: list[str],
    scene_durations: list[float],
    transitions: dict[int, SceneTransition],
    output_label: str,
) -> None:
    """``scene_durations`` are those of the extended scenes."""
    if not transitions:
        inputs = "".join(f"[{label}]" for label in scene_labels)
        graph.add_chain(f"{inputs}concat=n={len(scene_labels)}:v=1:a=0,format=yuv420p[{output_label}]")
        return
    joined, joined_duration = scene_labels[0], scene_durations[0]
    for index in range(1, len(scene_labels)):
        next_label = graph.new_label("joined_scenes")
        transition = transitions.get(index - 1)
        if transition is None:
            graph.add_chain(f"[{joined}][{scene_labels[index]}]concat=n=2:v=1:a=0[{next_label}]")
            joined_duration += scene_durations[index]
        else:
            offset = joined_duration - transition.duration_seconds
            graph.add_chain(
                f"[{joined}][{scene_labels[index]}]xfade=transition={XFADE_TRANSITIONS[transition.style]}"
                f":duration={transition.duration_seconds:.3f}:offset={offset:.3f}[{next_label}]"
            )
            joined_duration += scene_durations[index] - transition.duration_seconds
        joined = next_label
    graph.add_chain(f"[{joined}]format=yuv420p[{output_label}]")
