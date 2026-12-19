import { describe, expect, it } from 'vitest'
import { FULL_FRAME, fitAspectRatio, moveRect, resizeRect } from '../geometry'

const SOURCE_16_9 = 16 / 9

describe('fitAspectRatio', () => {
  it('reaches the target pixel ratio around the same center', () => {
    const fitted = fitAspectRatio(FULL_FRAME, 1, SOURCE_16_9)

    expect((fitted.width * SOURCE_16_9) / fitted.height).toBeCloseTo(1)
    expect(fitted.x + fitted.width / 2).toBeCloseTo(0.5)
    expect(fitted.height).toBeCloseTo(1)
  })
})

describe('moveRect', () => {
  it('keeps the rectangle inside the frame', () => {
    const moved = moveRect({ x: 0.7, y: 0.7, width: 0.2, height: 0.2 }, 0.5, -1)

    expect(moved).toEqual({ x: 0.8, y: 0, width: 0.2, height: 0.2 })
  })
})

describe('resizeRect', () => {
  it('keeps the aspect ratio and never leaves the frame', () => {
    const resized = resizeRect({ x: 0.5, y: 0.5, width: 0.2, height: 0.2 }, 0.9, SOURCE_16_9, SOURCE_16_9)

    expect(resized.x + resized.width).toBeLessThanOrEqual(1)
    expect(resized.y + resized.height).toBeLessThanOrEqual(1 + 1e-9)
    expect(resized.width / resized.height).toBeCloseTo(1)
  })
})
