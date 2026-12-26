import { describe, expect, it } from 'vitest'
import { containedPlacement, draggedAlignment, fillsSlot } from '../slotPlacement'

// Same cases as backend/tests/test_slot_placement.py: both sides must agree to the pixel.
const SLOT = { x: 0, y: 100, width: 1000, height: 500 }
const SOURCE = { width: 2000, height: 1000 }

describe('slot placement', () => {
  it('fills the slot with a crop of its shape', () => {
    const placement = containedPlacement({ x: 0, y: 0, width: 0.5, height: 0.5 }, SOURCE, SLOT, { x: 0.5, y: 0.5 })
    expect(placement).toEqual(SLOT)
    expect(fillsSlot(placement, SLOT)).toBe(true)
  })

  it('keeps the shape of a taller crop and places it where the user put it', () => {
    const square = { x: 0, y: 0, width: 0.25, height: 0.5 }
    expect(containedPlacement(square, SOURCE, SLOT, { x: 0.5, y: 0.5 })).toEqual({ x: 250, y: 100, width: 500, height: 500 })
    expect(containedPlacement(square, SOURCE, SLOT, { x: 1, y: 0.5 }).x).toBe(500)
  })

  it('fills the width with a wider crop', () => {
    const wide = containedPlacement({ x: 0, y: 0, width: 1, height: 0.25 }, SOURCE, SLOT, { x: 0.5, y: 0 })
    expect(wide).toEqual({ x: 0, y: 100, width: 1000, height: 126 })
  })

  it('moves only in the free space when dragged', () => {
    const crop = { x: 0, y: 0, width: 0.25, height: 0.5 }
    const alignment = { x: 0.5, y: 0.5 }
    const part = { part: 'game' as const, crop, slot: SLOT, alignment, placement: containedPlacement(crop, SOURCE, SLOT, alignment) }
    expect(draggedAlignment(part, 250, 80)).toEqual({ x: 1, y: 0.5 })
    expect(draggedAlignment(part, -1000, 0).x).toBe(0)
  })
})
