// Preview of the effects on the video itself (zoom, shake, colour filters), drawn before the
// banner and the frame. Export side: backend/clipstwitch/rendering/effects/content_effects.py.
import { isActiveAt } from '@/domain/effects'
import { SHAKE_PIXELS_PER_INTENSITY, shakeOffsetAt, zoomFactorAt } from '@/domain/effectCurves'
import type { CanvasSlot, ColorFilter, Effect, VerticalLayout, ZoomEffect } from '@/domain/types'
import type { ScratchCanvas } from './scratchCanvas'

/** CSS equivalents of the FFmpeg colour filters (close, not identical). */
const CSS_COLOR_FILTERS: Record<ColorFilter, string> = {
  black_and_white: 'grayscale(1)',
  vintage: 'sepia(0.55) contrast(1.05) saturate(0.85)',
  saturated: 'saturate(1.7)',
  warm: 'sepia(0.2) saturate(1.25) hue-rotate(-8deg)',
  cold: 'saturate(0.95) hue-rotate(12deg) brightness(1.02)',
  contrast: 'contrast(1.35) saturate(1.1)',
  negative: 'invert(1)',
}

function zoomRegion(effect: ZoomEffect, layout: VerticalLayout): CanvasSlot {
  if (effect.target === 'game') return layout.game_slot
  if (effect.target === 'cam') return layout.cam_slot
  return { x: 0, y: 0, width: layout.canvas_width, height: layout.canvas_height }
}

export function drawContentEffects(
  context: CanvasRenderingContext2D,
  scratch: ScratchCanvas,
  effects: Effect[],
  layout: VerticalLayout,
  timeSeconds: number,
): void {
  for (const effect of effects) {
    if (!isActiveAt(effect, timeSeconds)) continue
    const t = timeSeconds - effect.start_seconds
    if (effect.kind === 'zoom') drawZoom(context, scratch, effect, layout, t)
    else if (effect.kind === 'shake') drawShake(context, scratch, effect.intensity, effect.duration_seconds, layout, t)
    else if (effect.kind === 'color_filter') {
      const picture = scratch.snapshot(context)
      context.save()
      context.filter = CSS_COLOR_FILTERS[effect.color_filter]
      context.drawImage(picture, 0, 0)
      context.restore()
    }
  }
}

/** Zooms into the effect's region of the picture already drawn; `t` is the time since its start. */
export function drawZoom(
  context: CanvasRenderingContext2D,
  scratch: ScratchCanvas,
  effect: ZoomEffect,
  layout: VerticalLayout,
  t: number,
): void {
  const region = zoomRegion(effect, layout)
  const zoom = zoomFactorAt(effect, t)
  // Same as the export: the point at (center_x, center_y) of the region stays in place.
  const sourceWidth = region.width / zoom
  const sourceHeight = region.height / zoom
  const sourceX = region.x + (region.width - sourceWidth) * effect.center_x
  const sourceY = region.y + (region.height - sourceHeight) * effect.center_y
  const picture = scratch.snapshot(context)
  context.drawImage(picture, sourceX, sourceY, sourceWidth, sourceHeight, region.x, region.y, region.width, region.height)
}

function drawShake(
  context: CanvasRenderingContext2D,
  scratch: ScratchCanvas,
  intensity: number,
  duration: number,
  layout: VerticalLayout,
  t: number,
): void {
  const margin = intensity * SHAKE_PIXELS_PER_INTENSITY + 2
  const { canvas_width: width, canvas_height: height } = layout
  const offset = shakeOffsetAt(intensity, duration, t)
  // The export enlarges the picture by `margin` on each side, then moves the crop by `offset`.
  const scaleX = width / (width + 2 * margin)
  const scaleY = height / (height + 2 * margin)
  const picture = scratch.snapshot(context)
  context.drawImage(
    picture,
    (margin + offset.x) * scaleX,
    (margin + offset.y) * scaleY,
    width * scaleX,
    height * scaleY,
    0,
    0,
    width,
    height,
  )
}
