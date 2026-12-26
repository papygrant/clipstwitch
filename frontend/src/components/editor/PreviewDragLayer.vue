<script setup lang="ts">
import { computed, ref } from 'vue'
import { usePointerDrag } from '@/composables/usePointerDrag'
import { extraCapturePlacement } from '@/domain/extraCaptures'
import { draggedAlignment, placedParts, type PlacedPart } from '@/domain/slotPlacement'
import type { CanvasSlot, ExtraCapture, Scene, VerticalLayout } from '@/domain/types'
import { useEditorStore } from '@/stores/editorStore'
import { usePlayerStore } from '@/stores/playerStore'

/**
 * Invisible handles over the vertical preview: the cam, the game and the extra captures of the
 * current scene can be moved there with the mouse. The cam and the game move inside their slot
 * (when their shape leaves room), an extra capture anywhere in the video.
 */
const props = defineProps<{ layout: VerticalLayout }>()
const editor = useEditorStore()
const player = usePlayerStore()
const layer = ref<HTMLElement | null>(null)
const drag = usePointerDrag(() => layer.value)

const PART_LABELS = { cam: 'la cam', game: 'le jeu' } as const

const scene = computed<Scene | undefined>(() => editor.sceneAt(player.currentTime))
const source = computed(() => ({ width: editor.project?.source.width ?? 1920, height: editor.project?.source.height ?? 1080 }))
// Only a part that does not fill its slot can move.
const movableParts = computed(() =>
  scene.value
    ? placedParts(scene.value, props.layout, source.value).filter(
        (part) => part.placement.width < part.slot.width || part.placement.height < part.slot.height,
      )
    : [],
)
const captures = computed(() =>
  (scene.value?.extra_captures ?? []).map((capture) => ({
    capture,
    placement: extraCapturePlacement(capture, source.value, props.layout),
  })),
)

function boxStyle(box: CanvasSlot): Record<string, string> {
  return {
    left: `${(box.x / props.layout.canvas_width) * 100}%`,
    top: `${(box.y / props.layout.canvas_height) * 100}%`,
    width: `${(box.width / props.layout.canvas_width) * 100}%`,
    height: `${(box.height / props.layout.canvas_height) * 100}%`,
  }
}

function startMovingPart(event: PointerEvent, part: PlacedPart): void {
  const sceneId = scene.value!.id
  const kind = part.part === 'cam' ? 'cam_alignment' : 'game_alignment'
  drag.start(event, ({ deltaX, deltaY }) =>
    editor.updateSceneAlignment(
      sceneId,
      kind,
      draggedAlignment(part, deltaX * props.layout.canvas_width, deltaY * props.layout.canvas_height),
    ),
  )
}

function startMovingCapture(event: PointerEvent, capture: ExtraCapture): void {
  const sceneId = scene.value!.id
  const initial = { x: capture.center_x, y: capture.center_y }
  const clamp = (value: number) => Math.min(Math.max(value, 0), 1)
  drag.start(event, ({ deltaX, deltaY }) =>
    editor.updateExtraCapture(sceneId, capture.id, { center_x: clamp(initial.x + deltaX), center_y: clamp(initial.y + deltaY) }),
  )
}
</script>

<template>
  <div ref="layer" class="drag-layer">
    <div
      v-for="part in movableParts"
      :key="part.part"
      class="movable"
      :style="boxStyle(part.placement)"
      :title="`Glisser pour déplacer ${PART_LABELS[part.part]} dans sa zone`"
      @pointerdown="startMovingPart($event, part)"
    />
    <div
      v-for="{ capture, placement } in captures"
      :key="capture.id"
      class="movable capture"
      :style="boxStyle(placement)"
      title="Glisser pour déplacer la capture"
      @pointerdown="startMovingCapture($event, capture)"
    />
  </div>
</template>

<style scoped>
.drag-layer {
  position: absolute;
  inset: 0;
  pointer-events: none;
}

.movable {
  position: absolute;
  pointer-events: auto;
  cursor: move;
  touch-action: none;
  border: 2px dashed transparent;
  transition: border-color 0.12s ease;
}

.movable:hover {
  border-color: rgb(255 255 255 / 75%);
}

.movable.capture:hover {
  border-color: #ff9f1c;
}
</style>
