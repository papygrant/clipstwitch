import { describe, expect, it } from 'vitest'
import { FULL_FRAME, RESIZE_HANDLES, fitAspectRatio, moveRect, resizeFreely } from '../geometry'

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

describe('resizeFreely', () => {
  const rect = { x: 0.4, y: 0.4, width: 0.2, height: 0.2 }

  it('moves only the dragged side, in any proportions', () => {
    const resized = resizeFreely(rect, 'right', 0.1, 0.3)

    expect(resized).toEqual({ x: 0.4, y: 0.4, width: expect.closeTo(0.3), height: expect.closeTo(0.2) })
  })

  it('moves two sides from a corner, the opposite corner staying in place', () => {
    const resized = resizeFreely(rect, 'top-left', -0.1, -0.05)

    expect(resized.x + resized.width).toBeCloseTo(0.6)
    expect(resized.y + resized.height).toBeCloseTo(0.6)
    expect([resized.width, resized.height]).toEqual([expect.closeTo(0.3), expect.closeTo(0.25)])
  })

  it('never leaves the frame nor gets too small', () => {
    expect(resizeFreely(rect, 'bottom', 0, 0.9).height).toBeCloseTo(0.6)
    expect(resizeFreely(rect, 'left', 0.5, 0).width).toBeCloseTo(0.05)
  })

  it('works from every handle', () => {
    for (const handle of RESIZE_HANDLES) {
      const changed = resizeFreely(rect, handle, 0.05, 0.05)
      expect(changed).not.toEqual(rect)
    }
  })
})
