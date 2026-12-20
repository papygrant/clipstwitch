// Preview of the effects on the whole picture (flash, fades, zap), drawn over the banner.
// Export side: backend/clipstwitch/rendering/effects/screen_effects.py.
import { isActiveAt } from '@/domain/effects'
import { fadeWeightAt, flashWeightAt, zapWeightsAt } from '@/domain/effectCurves'
import type { Effect, VerticalLayout } from '@/domain/types'
import type { ScratchCanvas } from './scratchCanvas'

const ZAP_RGB_SHIFT_PIXELS = 18
const NOISE_WIDTH = 135
const NOISE_HEIGHT = 240

const noiseCanvas = document.createElement('canvas')
noiseCanvas.width = NOISE_WIDTH
noiseCanvas.height = NOISE_HEIGHT

/** New grey TV static, at low resolution (it is scaled up when drawn). */
function refreshNoise(): HTMLCanvasElement {
  const noiseContext = noiseCanvas.getContext('2d')!
  const pixels = noiseContext.createImageData(NOISE_WIDTH, NOISE_HEIGHT)
  for (let index = 0; index < pixels.data.length; index += 4) {
    const grey = Math.random() * 255
    pixels.data[index] = pixels.data[index + 1] = pixels.data[index + 2] = grey
    pixels.data[index + 3] = 255
  }
  noiseContext.putImageData(pixels, 0, 0)
  return noiseCanvas
}

export function drawScreenEffects(
  context: CanvasRenderingContext2D,
  scratch: ScratchCanvas,
  effects: Effect[],
  layout: VerticalLayout,
  timeSeconds: number,
): void {
  const { canvas_width: width, canvas_height: height } = layout
  for (const effect of effects) {
    if (!isActiveAt(effect, timeSeconds)) continue
    const t = timeSeconds - effect.start_seconds
    if (effect.kind === 'flash' || effect.kind === 'fade') {
      const weight =
        effect.kind === 'flash'
          ? flashWeightAt(effect.intensity, effect.duration_seconds, t)
          : fadeWeightAt(effect.mode, effect.duration_seconds, t)
      context.save()
      context.globalAlpha = weight
      context.fillStyle = effect.color
      context.fillRect(0, 0, width, height)
      context.restore()
    } else if (effect.kind === 'zap') {
      const weights = zapWeightsAt(effect.duration_seconds, t)
      const picture = scratch.snapshot(context)
      context.save()
      // Colour shift: a red copy to the left and a blue copy to the right.
      context.globalAlpha = weights.glitch * 0.5
      context.filter = 'sepia(1) saturate(6) hue-rotate(-50deg)'
      context.drawImage(picture, -ZAP_RGB_SHIFT_PIXELS, 0)
      context.filter = 'sepia(1) saturate(6) hue-rotate(180deg)'
      context.drawImage(picture, ZAP_RGB_SHIFT_PIXELS, 0)
      context.filter = 'none'
      context.globalAlpha = weights.static
      context.imageSmoothingEnabled = false
      context.drawImage(refreshNoise(), 0, 0, width, height)
      context.restore()
    }
  }
}
