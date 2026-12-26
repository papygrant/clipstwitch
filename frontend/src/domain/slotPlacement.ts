// Where the cam or the game lands inside its slot of the vertical video. Same rules as the
// export (backend/clipstwitch/domain/slot_placement.py): the crop keeps its shape, fills its slot
// in one direction, sits where the user moved it, and the rest of the slot is black.
import type { CanvasSlot, NormalizedRect, Scene, SlotAlignment, VerticalLayout } from './types'

/** A crop this close to the slot's shape fills it: rounding must not leave a thin black line. */
const SAME_SHAPE_TOLERANCE = 0.01

/** FFmpeg's YUV 4:2:0 needs even sizes (same rounding as the export). */
function even(value: number): number {
  return Math.max(2, Math.round(value / 2) * 2)
}

export function containedPlacement(
  crop: NormalizedRect,
  source: { width: number; height: number },
  slot: CanvasSlot,
  alignment: SlotAlignment,
): CanvasSlot {
  const cropAspectRatio = (crop.width * source.width) / Math.max(crop.height * source.height, 1e-6)
  const slotAspectRatio = slot.width / slot.height
  if (Math.abs(cropAspectRatio / slotAspectRatio - 1) <= SAME_SHAPE_TOLERANCE) return { ...slot }
  const width = cropAspectRatio >= slotAspectRatio ? slot.width : Math.min(even(slot.height * cropAspectRatio), slot.width)
  const height = cropAspectRatio >= slotAspectRatio ? Math.min(even(slot.width / cropAspectRatio), slot.height) : slot.height
  return {
    x: slot.x + Math.round((slot.width - width) * alignment.x),
    y: slot.y + Math.round((slot.height - height) * alignment.y),
    width,
    height,
  }
}

export function fillsSlot(placement: CanvasSlot, slot: CanvasSlot): boolean {
  return placement.width >= slot.width && placement.height >= slot.height
}

export type SlotPart = 'cam' | 'game'

export interface PlacedPart {
  part: SlotPart
  crop: NormalizedRect
  slot: CanvasSlot
  alignment: SlotAlignment
  placement: CanvasSlot
}

/** The cam and the game of a scene, with their slot and where they land in it. */
export function placedParts(scene: Scene, layout: VerticalLayout, source: { width: number; height: number }): PlacedPart[] {
  const parts: Omit<PlacedPart, 'placement'>[] =
    scene.layout === 'split' && scene.cam_crop
      ? [
          { part: 'cam', crop: scene.cam_crop, slot: layout.cam_slot, alignment: scene.cam_alignment },
          { part: 'game', crop: scene.game_crop, slot: layout.game_slot, alignment: scene.game_alignment },
        ]
      : [{ part: 'game', crop: scene.game_crop, slot: layout.single_slot, alignment: scene.game_alignment }]
  return parts.map((part) => ({ ...part, placement: containedPlacement(part.crop, source, part.slot, part.alignment) }))
}

/**
 * The alignment after the picture was dragged by (deltaX, deltaY) canvas pixels from where it
 * was at `initial`. Only the free space of the slot counts: a picture filling its slot one way
 * cannot move that way.
 */
export function draggedAlignment(initial: PlacedPart, deltaX: number, deltaY: number): SlotAlignment {
  const freeWidth = initial.slot.width - initial.placement.width
  const freeHeight = initial.slot.height - initial.placement.height
  const clamp = (value: number) => Math.min(Math.max(value, 0), 1)
  return {
    x: freeWidth > 0 ? clamp(initial.alignment.x + deltaX / freeWidth) : initial.alignment.x,
    y: freeHeight > 0 ? clamp(initial.alignment.y + deltaY / freeHeight) : initial.alignment.y,
  }
}
