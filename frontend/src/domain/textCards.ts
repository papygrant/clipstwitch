// When the intro text and the end screen are visible, in source time.
// Same timing as the export (backend/clipstwitch/rendering/render_pipeline.py).
import type { EndScreen, IntroText } from './types'
import type { TrimBounds } from './trim'

/** Fully visible from the start of the clip, then faded out at the end of its duration. */
export function introOpacity(intro: IntroText, trim: TrimBounds, timeSeconds: number): number {
  if (!intro.enabled) return 0
  const elapsed = timeSeconds - trim.start
  const duration = Math.min(intro.duration_seconds, trim.end - trim.start)
  if (elapsed < 0 || elapsed > duration) return 0
  const fadeStart = duration - intro.fade_out_seconds
  return elapsed <= fadeStart ? 1 : Math.max((duration - elapsed) / intro.fade_out_seconds, 0)
}

/** Faded in over the last seconds of the clip, then visible up to the end. */
export function endScreenOpacity(endScreen: EndScreen, trim: TrimBounds, timeSeconds: number): number {
  if (!endScreen.enabled || timeSeconds > trim.end) return 0
  const start = Math.max(trim.end - endScreen.duration_seconds, trim.start)
  const elapsed = timeSeconds - start
  if (elapsed < 0) return 0
  return endScreen.fade_in_seconds > 0 ? Math.min(elapsed / endScreen.fade_in_seconds, 1) : 1
}
