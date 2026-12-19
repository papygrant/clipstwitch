<script setup lang="ts">
import { CORNERS, type Corner, moveRect, resizeFromCorner } from '@/domain/geometry'
import type { NormalizedRect } from '@/domain/types'
import { usePointerDrag } from '@/composables/usePointerDrag'

const props = defineProps<{
  rect: NormalizedRect
  label: string
  color: string
  /** Width/height ratio of the slot this crop fills in the vertical video. */
  targetAspectRatio: number
  sourceAspectRatio: number
  referenceElement: HTMLElement | null
}>()

const emit = defineEmits<{ 'update:rect': [rect: NormalizedRect] }>()

const drag = usePointerDrag(() => props.referenceElement)

function startMove(event: PointerEvent): void {
  const initial = { ...props.rect }
  drag.start(event, ({ deltaX, deltaY }) => emit('update:rect', moveRect(initial, deltaX, deltaY)))
}

function startResize(event: PointerEvent, corner: Corner): void {
  const initial = { ...props.rect }
  drag.start(event, ({ deltaX, deltaY }) =>
    emit(
      'update:rect',
      resizeFromCorner(initial, corner, deltaX, deltaY, props.targetAspectRatio, props.sourceAspectRatio),
    ),
  )
}
</script>

<template>
  <div
    class="crop-rectangle"
    :style="{
      left: `${rect.x * 100}%`,
      top: `${rect.y * 100}%`,
      width: `${rect.width * 100}%`,
      height: `${rect.height * 100}%`,
      '--crop-color': color,
    }"
    @pointerdown="startMove"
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
  pointer-events: none;
}

.resize-handle {
  position: absolute;
  width: 16px;
  height: 16px;
  border-radius: 50%;
  background: var(--crop-color);
  border: 2px solid #fff;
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
