import { onBeforeUnmount } from 'vue'

export interface DragDelta {
  /** Movement since the drag started, in fractions of the reference element's size. */
  deltaX: number
  deltaY: number
}

/**
 * Tracks a pointer drag and reports the movement relative to a reference element
 * (the video), so that callers can work directly in normalized coordinates.
 *
 * Moves are reported at most once per displayed frame: a mouse can send several hundred events
 * per second, and applying each one would make the drag stutter.
 */
export function usePointerDrag(getReferenceElement: () => HTMLElement | null) {
  let cleanup: (() => void) | null = null

  function start(event: PointerEvent, onMove: (delta: DragDelta) => void, onEnd?: () => void): void {
    const reference = getReferenceElement()
    if (!reference || event.button !== 0) return
    event.preventDefault()
    event.stopPropagation()
    const bounds = reference.getBoundingClientRect()
    const startX = event.clientX
    const startY = event.clientY
    let pendingDelta: DragDelta | null = null
    let animationFrame = 0

    const flush = () => {
      animationFrame = 0
      if (pendingDelta) onMove(pendingDelta)
      pendingDelta = null
    }
    const handleMove = (moveEvent: PointerEvent) => {
      pendingDelta = {
        deltaX: (moveEvent.clientX - startX) / bounds.width,
        deltaY: (moveEvent.clientY - startY) / bounds.height,
      }
      if (!animationFrame) animationFrame = requestAnimationFrame(flush)
    }
    const handleUp = () => {
      cancelAnimationFrame(animationFrame)
      flush() // the last position is never lost
      cleanup?.()
      onEnd?.()
    }
    window.addEventListener('pointermove', handleMove)
    window.addEventListener('pointerup', handleUp, { once: true })
    window.addEventListener('pointercancel', handleUp, { once: true })
    cleanup = () => {
      cancelAnimationFrame(animationFrame)
      window.removeEventListener('pointermove', handleMove)
      window.removeEventListener('pointerup', handleUp)
      window.removeEventListener('pointercancel', handleUp)
      cleanup = null
    }
  }

  onBeforeUnmount(() => cleanup?.())

  return { start }
}
