// The time curves of the effects, mirrored from the export so the preview looks the same.
// Python side: backend/clipstwitch/rendering/effects/ (content_effects, screen_effects,
// overlay_effects). `t` is always the time since the start of the effect, in seconds.

import type { FadeMode, OverlayAnimation, ZoomEffect } from './types'

const clamp = (value: number, minimum: number, maximum: number) => Math.min(Math.max(value, minimum), maximum)

// --- content effects ----------------------------------------------------------------------

/** Zoom factor at `t`: constant for a punch, smoothstep from 1 for a progressive zoom. */
export function zoomFactorAt(effect: ZoomEffect, t: number): number {
  if (effect.motion === 'punch') return effect.zoom_factor
  const progress = clamp(t / effect.duration_seconds, 0, 1)
  return 1 + (effect.zoom_factor - 1) * progress * progress * (3 - 2 * progress)
}

export const SHAKE_PIXELS_PER_INTENSITY = 6
const SHAKE_DECAY = 0.6

/** Offset of the picture during a shake, in pixels of the vertical video. */
export function shakeOffsetAt(intensity: number, duration: number, t: number): { x: number; y: number } {
  const amplitude = intensity * SHAKE_PIXELS_PER_INTENSITY * (1 - (SHAKE_DECAY * t) / duration)
  return {
    x: amplitude * Math.sin(2 * Math.PI * t * 7.3) * Math.cos(2 * Math.PI * t * 3.1),
    y: amplitude * Math.sin(2 * Math.PI * t * 6.1 + 1.3),
  }
}

// --- screen effects -----------------------------------------------------------------------

/** Weight of the flash colour: full at once, then fading to 0. */
export function flashWeightAt(intensity: number, duration: number, t: number): number {
  return intensity * Math.max(0, 1 - t / duration)
}

/** Weight of the fade colour: up to 1 at the middle and back (dip), from 1 to 0 (opening, fade
 * in) or from 0 to 1 (closing, fade out). */
export function fadeWeightAt(mode: FadeMode, duration: number, t: number): number {
  if (mode === 'fade_in') return Math.max(0, 1 - t / duration)
  if (mode === 'fade_out') return Math.min(1, t / duration)
  return Math.max(0, 1 - Math.abs((2 * t) / duration - 1))
}

const ZAP_STATIC_HOLD = 0.15
const ZAP_STATIC_CLEAR = 0.55
const ZAP_GLITCH_HOLD = 0.3

function rampDown(t: number, holdUntil: number, zeroAt: number): number {
  return clamp(1 - (t - holdUntil) / Math.max(zeroAt - holdUntil, 0.001), 0, 1)
}

/** Zap: share of TV static, and share of the colour-shifted picture, at `t`. */
export function zapWeightsAt(duration: number, t: number): { static: number; glitch: number } {
  const glitch = rampDown(t, ZAP_GLITCH_HOLD * duration, duration)
  return { static: glitch * rampDown(t, ZAP_STATIC_HOLD * duration, ZAP_STATIC_CLEAR * duration), glitch }
}

// --- overlay effects (animated text, stickers) ------------------------------------------------

const ENTRANCE_SECONDS = 0.3
const EXIT_FADE_SECONDS = 0.25
const SLIDE_SECONDS = 0.35
const POP_START_SCALE = 0.4
const POP_PEAK_SCALE = 1.15
const POP_GROW_SECONDS = 0.18

export interface OverlayAppearance {
  scale: number
  opacity: number
  /** 0 = off screen to the left, 1 = at its place (slide animation). */
  slideProgress: number
}

export function overlayAppearanceAt(animation: OverlayAnimation, duration: number, t: number): OverlayAppearance {
  let scale = 1
  let opacity = 1
  let slideProgress = 1
  if (animation === 'pop') {
    if (t < POP_GROW_SECONDS) scale = POP_START_SCALE + ((POP_PEAK_SCALE - POP_START_SCALE) * t) / POP_GROW_SECONDS
    else if (t < ENTRANCE_SECONDS)
      scale = POP_PEAK_SCALE - ((POP_PEAK_SCALE - 1) * (t - POP_GROW_SECONDS)) / (ENTRANCE_SECONDS - POP_GROW_SECONDS)
  } else if (animation === 'fade') {
    opacity = clamp(t / ENTRANCE_SECONDS, 0, 1)
  } else {
    slideProgress = 1 - Math.pow(1 - clamp(t / SLIDE_SECONDS, 0, 1), 3)
  }
  if (duration > ENTRANCE_SECONDS + EXIT_FADE_SECONDS && t > duration - EXIT_FADE_SECONDS) {
    opacity *= clamp((duration - t) / EXIT_FADE_SECONDS, 0, 1)
  }
  return { scale, opacity, slideProgress }
}
