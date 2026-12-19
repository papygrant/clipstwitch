import { describe, expect, it } from 'vitest'
import { CORNERS, FULL_FRAME, fitAspectRatio, moveRect, resizeFromCorner } from '../geometry'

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

describe('resizeFromCorner', () => {
  const rect = { x: 0.4, y: 0.4, width: 0.2, height: 0.2 }

  it('keeps the opposite corner in place', () => {
    const resized = resizeFromCorner(rect, 'top-left', -0.1, 0, SOURCE_16_9, SOURCE_16_9)

    expect(resized.x + resized.width).toBeCloseTo(0.6)
    expect(resized.y + resized.height).toBeCloseTo(0.6)
    expect(resized.width).toBeCloseTo(0.3)
  })

  it('keeps the aspect ratio and never leaves the frame', () => {
    const resized = resizeFromCorner(rect, 'bottom-right', 0.9, 0.9, SOURCE_16_9, SOURCE_16_9)

    expect(resized.x + resized.width).toBeLessThanOrEqual(1 + 1e-9)
    expect(resized.y + resized.height).toBeLessThanOrEqual(1 + 1e-9)
    expect(resized.width / resized.height).toBeCloseTo(1)
  })

  it('works from every corner', () => {
    for (const corner of CORNERS) {
      const grown = resizeFromCorner(rect, corner, 0.05, 0.05, SOURCE_16_9, SOURCE_16_9)
      expect(grown.width).not.toBeCloseTo(rect.width)
    }
  })
})
