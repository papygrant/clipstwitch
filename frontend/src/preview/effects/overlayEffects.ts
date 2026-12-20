// Preview of the animated texts and stickers. Export side:
// backend/clipstwitch/rendering/effects/overlay_effects.py (same curves and placement).
import { isActiveAt } from '@/domain/effects'
import { overlayAppearanceAt } from '@/domain/effectCurves'
import type { Effect, VerticalLayout } from '@/domain/types'

const clamp = (value: number, minimum: number, maximum: number) => Math.min(Math.max(value, minimum), maximum)

/** Picture of each text or sticker effect, by effect id, at its size in the video (pixels). */
export type OverlayEffectImages = Map<string, { image: HTMLImageElement; width: number; height: number }>

export function drawOverlayEffects(
  context: CanvasRenderingContext2D,
  effects: Effect[],
  images: OverlayEffectImages,
  layout: VerticalLayout,
  timeSeconds: number,
): void {
  for (const effect of effects) {
    if ((effect.kind !== 'text' && effect.kind !== 'sticker') || !isActiveAt(effect, timeSeconds)) continue
    const picture = images.get(effect.id)
    if (!picture?.image.complete || !picture.image.naturalWidth) continue
    const appearance = overlayAppearanceAt(effect.animation, effect.duration_seconds, timeSeconds - effect.start_seconds)
    const width = picture.width * appearance.scale
    const height = picture.height * appearance.scale
    const centerX = effect.center_x * layout.canvas_width
    const centerY = effect.center_y * layout.canvas_height
    let x = clamp(centerX - width / 2, 0, layout.canvas_width - width)
    const y = clamp(centerY - height / 2, 0, layout.canvas_height - height)
    x -= (1 - appearance.slideProgress) * (centerX + width / 2)
    context.save()
    context.globalAlpha = appearance.opacity
    context.drawImage(picture.image, x, y, width, height)
    context.restore()
  }
}
