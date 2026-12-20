// Where the transitions between scenes (crossfade, slide) happen, like in the export
// (backend/clipstwitch/domain/scene_transitions.py): a transition is tied to the scene cut
// closest to its middle and centred on it, and never lasts longer than either scene.
import type { Effect, Scene, TransitionStyle } from './types'

export interface SceneTransition {
  style: TransitionStyle
  durationSeconds: number
}

/** Cut index -> transition, where cut `i` is between `scenes[i]` and `scenes[i + 1]`. */
export function sceneTransitions(effects: Effect[], scenes: Scene[]): Map<number, SceneTransition> {
  const transitions = new Map<number, SceneTransition>()
  const cuts = scenes.slice(0, -1).map((scene) => scene.end_seconds)
  for (const effect of effects) {
    if (effect.kind !== 'transition' || cuts.length === 0) continue
    const middle = effect.start_seconds + effect.duration_seconds / 2
    let index = 0
    cuts.forEach((cut, cutIndex) => {
      if (Math.abs(cut - middle) < Math.abs(cuts[index]! - middle)) index = cutIndex
    })
    if (transitions.has(index) || Math.abs(cuts[index]! - middle) > effect.duration_seconds / 2) continue
    const before = scenes[index]!
    const after = scenes[index + 1]!
    const durationSeconds = Math.min(
      effect.duration_seconds,
      before.end_seconds - before.start_seconds,
      after.end_seconds - after.start_seconds,
    )
    if (durationSeconds >= 0.05) transitions.set(index, { style: effect.style, durationSeconds })
  }
  return transitions
}

export interface ActiveSceneTransition {
  from: Scene
  to: Scene
  style: TransitionStyle
  /** 0 at the start of the transition, 1 at its end. */
  progress: number
}

/** The transition being played at `timeSeconds`, if any. */
export function sceneTransitionAt(effects: Effect[], scenes: Scene[], timeSeconds: number): ActiveSceneTransition | null {
  for (const [index, transition] of sceneTransitions(effects, scenes)) {
    const start = scenes[index]!.end_seconds - transition.durationSeconds / 2
    const progress = (timeSeconds - start) / transition.durationSeconds
    if (progress >= 0 && progress < 1) {
      return { from: scenes[index]!, to: scenes[index + 1]!, style: transition.style, progress }
    }
  }
  return null
}
