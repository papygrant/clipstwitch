// Same rules as backend/clipstwitch/domain/geometry.py, so the preview matches the export.
import type { CanvasSlot, NormalizedRect } from './types'

export const FULL_FRAME: NormalizedRect = { x: 0, y: 0, width: 1, height: 1 }

export function aspectRatioOf(slot: CanvasSlot): number {
  return slot.width / slot.height
}

/** Build a rectangle around a center, shifted so that it stays inside the frame. */
export function centeredRect(centerX: number, centerY: number, width: number, height: number): NormalizedRect {
  const boundedWidth = Math.min(width, 1)
  const boundedHeight = Math.min(height, 1)
  return {
    x: clamp(centerX - boundedWidth / 2, 0, 1 - boundedWidth),
    y: clamp(centerY - boundedHeight / 2, 0, 1 - boundedHeight),
    width: boundedWidth,
    height: boundedHeight,
  }
}

/** Shrink a rectangle around its center until, in pixels, it has the target aspect ratio. */
export function fitAspectRatio(
  rect: NormalizedRect,
  targetAspectRatio: number,
  sourceAspectRatio: number,
): NormalizedRect {
  const pixelAspectRatio = (rect.width * sourceAspectRatio) / rect.height
  const centerX = rect.x + rect.width / 2
  const centerY = rect.y + rect.height / 2
  if (pixelAspectRatio > targetAspectRatio) {
    return centeredRect(centerX, centerY, (rect.height * targetAspectRatio) / sourceAspectRatio, rect.height)
  }
  return centeredRect(centerX, centerY, rect.width, (rect.width * sourceAspectRatio) / targetAspectRatio)
}

/** Move a rectangle by a delta, keeping it inside the frame. */
export function moveRect(rect: NormalizedRect, deltaX: number, deltaY: number): NormalizedRect {
  return {
    ...rect,
    x: clamp(rect.x + deltaX, 0, 1 - rect.width),
    y: clamp(rect.y + deltaY, 0, 1 - rect.height),
  }
}

/** The handles of a crop: its four corners and its four sides. */
export type ResizeHandle = 'top-left' | 'top' | 'top-right' | 'right' | 'bottom-right' | 'bottom' | 'bottom-left' | 'left'

export const RESIZE_HANDLES: ResizeHandle[] = [
  'top-left',
  'top',
  'top-right',
  'right',
  'bottom-right',
  'bottom',
  'bottom-left',
  'left',
]

const MINIMUM_CROP_SIZE = 0.05

/**
 * Resize by dragging a corner or a side, in any proportions: the opposite side stays in place and
 * the rectangle never leaves the frame. Deltas are in fractions of the frame size.
 */
export function resizeFreely(rect: NormalizedRect, handle: ResizeHandle, deltaX: number, deltaY: number): NormalizedRect {
  let left = rect.x
  let right = rect.x + rect.width
  let top = rect.y
  let bottom = rect.y + rect.height
  if (handle.endsWith('left')) left = clamp(left + deltaX, 0, right - MINIMUM_CROP_SIZE)
  if (handle.endsWith('right')) right = clamp(right + deltaX, left + MINIMUM_CROP_SIZE, 1)
  if (handle.startsWith('top')) top = clamp(top + deltaY, 0, bottom - MINIMUM_CROP_SIZE)
  if (handle.startsWith('bottom')) bottom = clamp(bottom + deltaY, top + MINIMUM_CROP_SIZE, 1)
  return { x: left, y: top, width: right - left, height: bottom - top }
}

export function clamp(value: number, minimum: number, maximum: number): number {
  return Math.min(Math.max(value, minimum), maximum)
}
