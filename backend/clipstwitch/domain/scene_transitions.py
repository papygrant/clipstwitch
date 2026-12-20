"""Where the transitions between scenes (crossfade, slide) happen.

A transition effect is tied to the scene cut closest to its middle, and is centred on it: the
outgoing scene goes on for half the transition after the cut, the incoming one starts half the
transition before it, and both are mixed. The video keeps its length. The preview uses the same
rules: frontend/src/domain/sceneTransitions.ts.
"""

from dataclasses import dataclass

from .effects import Effect, SceneTransitionEffect, TransitionStyle
from .project import Scene


@dataclass(frozen=True)
class SceneTransition:
    style: TransitionStyle
    duration_seconds: float

    @property
    def half_seconds(self) -> float:
        return self.duration_seconds / 2


def scene_transitions(effects: list[Effect], scenes: list[Scene]) -> dict[int, SceneTransition]:
    """Cut index -> transition, where cut ``i`` is between ``scenes[i]`` and ``scenes[i + 1]``.

    A transition never lasts longer than either scene, and the first one placed on a cut wins.
    """
    transitions: dict[int, SceneTransition] = {}
    cuts = [scene.end_seconds for scene in scenes[:-1]]
    for effect in effects:
        if not isinstance(effect, SceneTransitionEffect) or not cuts:
            continue
        middle = effect.start_seconds + effect.duration_seconds / 2
        index = min(range(len(cuts)), key=lambda cut_index: abs(cuts[cut_index] - middle))
        if index in transitions or abs(cuts[index] - middle) > effect.duration_seconds / 2:
            continue
        before, after = scenes[index], scenes[index + 1]
        duration = min(
            effect.duration_seconds,
            before.end_seconds - before.start_seconds,
            after.end_seconds - after.start_seconds,
        )
        if duration >= 0.05:
            transitions[index] = SceneTransition(style=effect.style, duration_seconds=duration)
    return transitions
