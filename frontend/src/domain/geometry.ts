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

export type Corner = 'top-left' | 'top-right' | 'bottom-left' | 'bottom-right'

export const CORNERS: Corner[] = ['top-left', 'top-right', 'bottom-left', 'bottom-right']

const MINIMUM_CROP_WIDTH = 0.05

/**
 * Resize by dragging one corner: the opposite corner stays in place, the pixel aspect ratio is
 * kept, and the rectangle never leaves the frame. Deltas are in fractions of the frame size.
 */
export function resizeFromCorner(
  rect: NormalizedRect,
  corner: Corner,
  deltaX: number,
  deltaY: number,
  targetAspectRatio: number,
  sourceAspectRatio: number,
): NormalizedRect {
  const growsRight = corner.endsWith('right')
  const growsDown = corner.startsWith('bottom')
  const anchorX = growsRight ? rect.x : rect.x + rect.width
  const anchorY = growsDown ? rect.y : rect.y + rect.height
  const heightToWidth = targetAspectRatio / sourceAspectRatio

  // Follow whichever direction the pointer moved the most.
  const widthFromHorizontalMove = rect.width + (growsRight ? deltaX : -deltaX)
  const widthFromVerticalMove = (rect.height + (growsDown ? deltaY : -deltaY)) * heightToWidth
  const requestedWidth =
    Math.abs(widthFromHorizontalMove - rect.width) >= Math.abs(widthFromVerticalMove - rect.width)
      ? widthFromHorizontalMove
      : widthFromVerticalMove

  const roomX = growsRight ? 1 - anchorX : anchorX
  const roomY = growsDown ? 1 - anchorY : anchorY
  const width = clamp(requestedWidth, MINIMUM_CROP_WIDTH, Math.min(roomX, roomY * heightToWidth))
  const height = width / heightToWidth
  return {
    x: growsRight ? anchorX : anchorX - width,
    y: growsDown ? anchorY : anchorY - height,
    width,
    height,
  }
}

export function clamp(value: number, minimum: number, maximum: number): number {
  return Math.min(Math.max(value, minimum), maximum)
}

/** Resize by dragging one corner, in any proportions (the opposite corner stays in place). */
export function resizeFreelyFromCorner(rect: NormalizedRect, corner: Corner, deltaX: number, deltaY: number): NormalizedRect {
  const growsRight = corner.endsWith('right')
  const growsDown = corner.startsWith('bottom')
  const anchorX = growsRight ? rect.x : rect.x + rect.width
  const anchorY = growsDown ? rect.y : rect.y + rect.height
  const width = clamp(rect.width + (growsRight ? deltaX : -deltaX), MINIMUM_CROP_WIDTH, growsRight ? 1 - anchorX : anchorX)
  const height = clamp(rect.height + (growsDown ? deltaY : -deltaY), MINIMUM_CROP_WIDTH, growsDown ? 1 - anchorY : anchorY)
  return {
    x: growsRight ? anchorX : anchorX - width,
    y: growsDown ? anchorY : anchorY - height,
    width,
    height,
  }
}
