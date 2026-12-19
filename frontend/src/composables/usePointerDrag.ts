import { onBeforeUnmount } from 'vue'

export interface DragDelta {
  /** Movement since the drag started, in fractions of the reference element's size. */
  deltaX: number
  deltaY: number
}

/**
 * Tracks a pointer drag and reports the movement relative to a reference element
 * (the video), so that callers can work directly in normalized coordinates.
 */
export function usePointerDrag(getReferenceElement: () => HTMLElement | null) {
  let cleanup: (() => void) | null = null

  function start(event: PointerEvent, onMove: (delta: DragDelta) => void, onEnd?: () => void): void {
    const reference = getReferenceElement()
    if (!reference) return
    event.preventDefault()
    event.stopPropagation()
    const bounds = reference.getBoundingClientRect()
    const startX = event.clientX
    const startY = event.clientY

    const handleMove = (moveEvent: PointerEvent) =>
      onMove({
        deltaX: (moveEvent.clientX - startX) / bounds.width,
        deltaY: (moveEvent.clientY - startY) / bounds.height,
      })
    const handleUp = () => {
      cleanup?.()
      onEnd?.()
    }
    window.addEventListener('pointermove', handleMove)
    window.addEventListener('pointerup', handleUp, { once: true })
    cleanup = () => {
      window.removeEventListener('pointermove', handleMove)
      window.removeEventListener('pointerup', handleUp)
      cleanup = null
    }
  }

  onBeforeUnmount(() => cleanup?.())

  return { start }
}
