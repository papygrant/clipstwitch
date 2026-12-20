import { describe, expect, it } from 'vitest'
import { extraCapturePlacement, newExtraCapture } from '../extraCaptures'
import type { VerticalLayout } from '../types'

const LAYOUT = { canvas_width: 1080, canvas_height: 1920 } as VerticalLayout
const SOURCE = { width: 1920, height: 1080 }

describe('extra capture placement', () => {
  it('keeps the proportions of its crop (same numbers as the backend test)', () => {
    const capture = { ...newExtraCapture('a'), source_crop: { x: 0.8, y: 0, width: 0.2, height: 0.2 }, width: 0.4 }
    const placement = extraCapturePlacement(capture, SOURCE, LAYOUT)
    expect(placement.width).toBe(432)
    expect(placement.height).toBe(244)
  })

  it('stays inside the video', () => {
    const capture = { ...newExtraCapture('a'), source_crop: { x: 0, y: 0, width: 1, height: 1 }, center_x: 1, center_y: 0, width: 0.5 }
    const placement = extraCapturePlacement(capture, SOURCE, LAYOUT)
    expect(placement.x + placement.width).toBe(1080)
    expect(placement.y).toBe(0)
  })
})
