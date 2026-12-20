<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import SelectButton from 'primevue/selectbutton'
import { projectsApi } from '@/api/projectsApi'
import { useEffectImages } from '@/composables/useEffectImages'
import { useEffectPlayback } from '@/composables/useEffectPlayback'
import { VerticalFrameRenderer } from '@/preview/verticalFrameRenderer'
import { useEditorStore } from '@/stores/editorStore'
import { useLayoutStore } from '@/stores/layoutStore'
import { usePlayerStore } from '@/stores/playerStore'

const editor = useEditorStore()
const player = usePlayerStore()
const layouts = useLayoutStore()

const effectImages = useEffectImages()
useEffectPlayback()

const canvas = ref<HTMLCanvasElement | null>(null)
const visibleSafeZone = ref<string | null>('tiktok')
const OVERLAY_REFRESH_DELAY_MS = 800

const layout = computed(() => editor.verticalLayout)
const safeZone = computed(() => layouts.safeZones.find((zone) => zone.platform === visibleSafeZone.value))
const safeZoneOptions = computed(() => [
  { label: 'Aucune', value: null },
  ...layouts.safeZones.map((zone) => ({ label: zone.label, value: zone.platform })),
])

// The banner and frame are drawn by the backend (same image as in the export),
// and reloaded after each change.
const overlay = new Image()
let overlayTimer: ReturnType<typeof setTimeout> | undefined
watch(
  () => [editor.project?.branding, editor.project?.frame],
  () => {
    clearTimeout(overlayTimer)
    overlayTimer = setTimeout(async () => {
      if (!editor.project) return
      await editor.flushSave()
      overlay.src = projectsApi.overlayUrl(editor.project.id, editor.project.updated_at)
    }, OVERLAY_REFRESH_DELAY_MS)
  },
  { immediate: true, deep: true },
)

// The intro text image is drawn by the backend too.
const introImage = new Image()
let introTimer: ReturnType<typeof setTimeout> | undefined
watch(
  () => editor.project?.intro_text,
  () => {
    clearTimeout(introTimer)
    introTimer = setTimeout(async () => {
      if (!editor.project) return
      await editor.flushSave()
      introImage.src = projectsApi.introTextUrl(editor.project.id, editor.project.updated_at)
    }, OVERLAY_REFRESH_DELAY_MS)
  },
  { immediate: true, deep: true },
)

let animationFrame = 0
let renderer: VerticalFrameRenderer | null = null

function drawLoop(): void {
  const project = editor.project
  if (renderer && project && layout.value && player.videoElement) {
    const time = player.currentTime
    renderer.draw({
      video: player.videoElement,
      scene: editor.sceneAt(time),
      layout: layout.value,
      overlay,
      introImage,
      introText: project.intro_text,
      timeSeconds: time,
      effects: project.effects,
      effectImages: effectImages.value,
    })
  }
  animationFrame = requestAnimationFrame(drawLoop)
}

function percentOfHeight(pixels: number): string {
  return `${(pixels / (layout.value?.canvas_height ?? 1920)) * 100}%`
}

function percentOfWidth(pixels: number): string {
  return `${(pixels / (layout.value?.canvas_width ?? 1080)) * 100}%`
}

onMounted(() => {
  const context = canvas.value?.getContext('2d')
  if (context) renderer = new VerticalFrameRenderer(context)
  animationFrame = requestAnimationFrame(drawLoop)
})
onBeforeUnmount(() => {
  cancelAnimationFrame(animationFrame)
  clearTimeout(overlayTimer)
  clearTimeout(introTimer)
})
</script>

<template>
  <div v-if="layout" class="vertical-preview">
    <div class="phone-area">
      <div class="phone-frame">
        <canvas ref="canvas" :width="layout.canvas_width" :height="layout.canvas_height" />
        <div v-if="safeZone" class="safe-zone-overlay">
          <div class="ui-area" :style="{ top: 0, left: 0, right: 0, height: percentOfHeight(safeZone.top) }" />
          <div class="ui-area" :style="{ bottom: 0, left: 0, right: 0, height: percentOfHeight(safeZone.bottom) }" />
          <div
            class="ui-area"
            :style="{
              top: percentOfHeight(safeZone.top),
              bottom: percentOfHeight(safeZone.bottom),
              right: 0,
              width: percentOfWidth(safeZone.right),
            }"
          />
        </div>
      </div>
    </div>
    <div class="safe-zone-picker">
      <small class="muted">Zones masquées par l'interface :</small>
      <SelectButton v-model="visibleSafeZone" :options="safeZoneOptions" option-label="label" option-value="value" size="small" />
    </div>
  </div>
</template>

<style scoped>
.vertical-preview {
  height: 100%;
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 0.75rem;
}

/* The phone takes the largest 9:16 size that fits the column. */
.phone-area {
  flex: 0 1 auto;
  min-height: 0;
  width: 100%;
  aspect-ratio: 9 / 16;
  container-type: size;
  display: flex;
  justify-content: center;
}

.phone-frame {
  position: relative;
  width: min(100cqw, 100cqh * 9 / 16);
  height: fit-content;
  aspect-ratio: 9 / 16;
  border-radius: 18px;
  overflow: hidden;
  border: 3px solid var(--border-subtle);
  background: #000;
}

canvas {
  width: 100%;
  height: 100%;
  display: block;
}

.safe-zone-overlay {
  position: absolute;
  inset: 0;
  pointer-events: none;
}

.ui-area {
  position: absolute;
  background: repeating-linear-gradient(45deg, rgb(255 79 79 / 28%) 0 10px, rgb(255 79 79 / 12%) 10px 20px);
  border: 1px dashed rgb(255 79 79 / 70%);
}

.safe-zone-picker {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 0.35rem;
  width: 100%;
}

.safe-zone-picker :deep(.p-selectbutton) {
  flex-wrap: wrap;
  justify-content: center;
}
</style>
