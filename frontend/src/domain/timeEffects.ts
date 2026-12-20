// Effects that change the playback itself: the freeze frame and the instant replay.
// The export plays them in segments (backend/clipstwitch/domain/playback_timeline.py); the preview
// plays them live (composables/useTimeEffectsPlayback.ts) with these same rules.
import { effectEnd } from './effects'
import type { Effect, FreezeFrameEffect, InstantReplayEffect, ZoomEffect } from './types'

/** How long the rewind of an instant replay lasts, whatever the length of the moment. */
export const REWIND_SECONDS = 0.6
/** Middle of the "REPLAY" label, as a fraction of the video's height. */
export const REPLAY_LABEL_CENTER_Y = 0.16

/** What the preview is playing instead of the plain source, if anything. */
export type ActiveTimeEffect =
  | { phase: 'freeze'; effect: FreezeFrameEffect; /** 0..1 */ progress: number }
  | { phase: 'rewind'; effect: InstantReplayEffect }
  | { phase: 'replay'; effect: InstantReplayEffect }

/**
 * The time effect whose moment playback reached between `fromSeconds` (excluded) and
 * `toSeconds`: a freeze frame at its start, an instant replay at its end.
 */
export function timeEffectReached(
  effects: Effect[],
  fromSeconds: number,
  toSeconds: number,
): FreezeFrameEffect | InstantReplayEffect | null {
  let reached: { effect: FreezeFrameEffect | InstantReplayEffect; at: number } | null = null
  for (const effect of effects) {
    const at = effect.kind === 'freeze' ? effect.start_seconds : effect.kind === 'replay' ? effectEnd(effect) : null
    if (at === null || at <= fromSeconds || at > toSeconds) continue
    if (effect.kind !== 'freeze' && effect.kind !== 'replay') continue
    if (!reached || at < reached.at) reached = { effect, at }
  }
  return reached?.effect ?? null
}

/** The slow zoom of a freeze frame, as a progressive zoom effect lasting the whole pause. */
export function freezeZoom(effect: FreezeFrameEffect): ZoomEffect | null {
  if (effect.zoom_factor < 1.05) return null
  return {
    id: `${effect.id}-zoom`,
    kind: 'zoom',
    start_seconds: 0,
    duration_seconds: effect.duration_seconds,
    zoom_factor: effect.zoom_factor,
    target: effect.target,
    center_x: effect.center_x,
    center_y: effect.center_y,
    motion: 'progressive',
  }
}

/** True when the "REPLAY" label of `active` is shown (during the rewind and the second showing). */
export function showsReplayLabel(active: ActiveTimeEffect | null): active is Exclude<ActiveTimeEffect, { phase: 'freeze' }> {
  return active !== null && active.phase !== 'freeze' && active.effect.show_label
}
