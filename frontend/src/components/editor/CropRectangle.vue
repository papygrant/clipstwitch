<script setup lang="ts">
import { ref } from 'vue'
import { CORNERS, type Corner, moveRect, resizeFreelyFromCorner, resizeFromCorner } from '@/domain/geometry'
import type { NormalizedRect } from '@/domain/types'
import { usePointerDrag } from '@/composables/usePointerDrag'

const props = defineProps<{
  rect: NormalizedRect
  label: string
  color: string
  /** Width/height ratio of the slot this crop fills in the vertical video; ``null``: any shape. */
  targetAspectRatio: number | null
  sourceAspectRatio: number
  /** Size of the source in pixels: the arrow keys move the crop one source pixel at a time. */
  sourceWidth: number
  sourceHeight: number
  referenceElement: HTMLElement | null
}>()

const emit = defineEmits<{ 'update:rect': [rect: NormalizedRect] }>()

const ARROW_STEPS: Record<string, [number, number]> = {
  ArrowLeft: [-1, 0],
  ArrowRight: [1, 0],
  ArrowUp: [0, -1],
  ArrowDown: [0, 1],
}
const FAST_STEP_PIXELS = 10

const element = ref<HTMLElement | null>(null)
const isDragging = ref(false)
const drag = usePointerDrag(() => props.referenceElement)

function startMove(event: PointerEvent): void {
  element.value?.focus({ preventScroll: true }) // the focused crop is the one the arrow keys move
  const initial = { ...props.rect }
  isDragging.value = true
  drag.start(
    event,
    ({ deltaX, deltaY }) => emit('update:rect', moveRect(initial, deltaX, deltaY)),
    () => (isDragging.value = false),
  )
}

function startResize(event: PointerEvent, corner: Corner): void {
  element.value?.focus({ preventScroll: true })
  const initial = { ...props.rect }
  isDragging.value = true
  drag.start(
    event,
    ({ deltaX, deltaY }) =>
      emit(
        'update:rect',
        props.targetAspectRatio === null
          ? resizeFreelyFromCorner(initial, corner, deltaX, deltaY)
          : resizeFromCorner(initial, corner, deltaX, deltaY, props.targetAspectRatio, props.sourceAspectRatio),
      ),
    () => (isDragging.value = false),
  )
}

/** Arrow keys: one source pixel; with Shift: ten. */
function moveWithKeyboard(event: KeyboardEvent): void {
  const step = ARROW_STEPS[event.key]
  if (!step) return
  event.preventDefault()
  event.stopPropagation()
  const pixels = event.shiftKey ? FAST_STEP_PIXELS : 1
  emit('update:rect', moveRect(props.rect, (step[0] * pixels) / props.sourceWidth, (step[1] * pixels) / props.sourceHeight))
}
</script>

<template>
  <div
    ref="element"
    class="crop-rectangle"
    :class="{ dragging: isDragging }"
    tabindex="0"
    role="group"
    :aria-label="`Cadre ${label} : glisser pour déplacer, flèches du clavier pour ajuster`"
    :style="{
      left: `${rect.x * 100}%`,
      top: `${rect.y * 100}%`,
      width: `${rect.width * 100}%`,
      height: `${rect.height * 100}%`,
      '--crop-color': color,
    }"
    @pointerdown="startMove"
    @keydown="moveWithKeyboard"
  >
    <span class="crop-label">{{ label }}</span>
    <span
      v-for="corner in CORNERS"
      :key="corner"
      class="resize-handle"
      :class="corner"
      title="Redimensionner"
      @pointerdown="startResize($event, corner)"
    />
  </div>
</template>

<style scoped>
.crop-rectangle {
  position: absolute;
  border: 3px solid var(--crop-color);
  background: color-mix(in srgb, var(--crop-color) 12%, transparent);
  cursor: move;
  touch-action: none;
  outline: none;
  transition: box-shadow 0.12s ease, background-color 0.12s ease;
}

/* Selected (focused) crop: the arrow keys move it. */
.crop-rectangle:focus-visible,
.crop-rectangle:focus {
  z-index: 2;
  background: color-mix(in srgb, var(--crop-color) 22%, transparent);
  box-shadow:
    0 0 0 2px #fff,
    0 0 18px color-mix(in srgb, var(--crop-color) 70%, transparent);
}

.crop-rectangle.dragging {
  cursor: grabbing;
}

.crop-label {
  position: absolute;
  top: 0;
  left: 50%;
  transform: translateX(-50%);
  padding: 0.1rem 0.45rem;
  background: var(--crop-color);
  color: #fff;
  font-size: 0.75rem;
  font-weight: 800;
  white-space: nowrap;
  pointer-events: none;
}

.resize-handle {
  position: absolute;
  width: 16px;
  height: 16px;
  border-radius: 50%;
  background: var(--crop-color);
  border: 2px solid #fff;
  transition: transform 0.12s ease;
}

.resize-handle:hover {
  transform: scale(1.3);
}

/* A larger invisible hit area makes the corners easier to grab. */
.resize-handle::after {
  content: '';
  position: absolute;
  inset: -8px;
}

.resize-handle.top-left {
  left: -9px;
  top: -9px;
  cursor: nwse-resize;
}

.resize-handle.top-right {
  right: -9px;
  top: -9px;
  cursor: nesw-resize;
}

.resize-handle.bottom-left {
  left: -9px;
  bottom: -9px;
  cursor: nesw-resize;
}

.resize-handle.bottom-right {
  right: -9px;
  bottom: -9px;
  cursor: nwse-resize;
}
</style>
