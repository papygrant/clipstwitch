<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import SelectButton from 'primevue/selectbutton'
import { projectsApi } from '@/api/projectsApi'
import { useEffectImages } from '@/composables/useEffectImages'
import { useEffectPlayback } from '@/composables/useEffectPlayback'
import { useMusicPlayback } from '@/composables/useMusicPlayback'
import { useServerImage } from '@/composables/useServerImage'
import { useTimeEffectsPlayback } from '@/composables/useTimeEffectsPlayback'
import { expandEffects } from '@/domain/effects'
import { sceneTransitionAt } from '@/domain/sceneTransitions'
import { VerticalFrameRenderer } from '@/preview/verticalFrameRenderer'
import { useEditorStore } from '@/stores/editorStore'
import { useLayoutStore } from '@/stores/layoutStore'
import { usePlayerStore } from '@/stores/playerStore'
import PreviewDragLayer from './PreviewDragLayer.vue'

const editor = useEditorStore()
const player = usePlayerStore()
const layouts = useLayoutStore()

const effectImages = useEffectImages()
useEffectPlayback()
useTimeEffectsPlayback()
useMusicPlayback()

const canvas = ref<HTMLCanvasElement | null>(null)
const visibleSafeZone = ref<string | null>('tiktok')

const layout = computed(() => editor.verticalLayout)
const renderedEffects = computed(() => expandEffects(editor.project?.effects ?? []))
const safeZone = computed(() => layouts.safeZones.find((zone) => zone.platform === visibleSafeZone.value))
const safeZoneOptions = computed(() => [
  { label: 'Aucune', value: null },
  ...layouts.safeZones.map((zone) => ({ label: zone.label, value: zone.platform })),
])

// The preview is redrawn only when something changed: while playing, after a seek, an edit or
// a new picture. Redrawing a 1080x1920 canvas for nothing would slow the whole interface down.
let needsRedraw = true
const requestRedraw = () => (needsRedraw = true)
watch(() => editor.project, requestRedraw, { deep: true })
watch(effectImages, requestRedraw)

const overlay = useServerImage(
  () => [editor.project?.branding, editor.project?.frame],
  (projectId, version) => projectsApi.overlayUrl(projectId, version),
  requestRedraw,
)
const introImage = useServerImage(
  () => editor.project?.intro_text,
  (projectId, version) => projectsApi.textCardUrl(projectId, 'intro', version),
  requestRedraw,
)
const endScreenImage = useServerImage(
  () => editor.project?.end_screen,
  (projectId, version) => projectsApi.textCardUrl(projectId, 'end', version),
  requestRedraw,
)

let animationFrame = 0
let renderer: VerticalFrameRenderer | null = null
let lastDrawnTime = -1

function drawLoop(): void {
  const project = editor.project
  const video = player.videoElement
  if (renderer && project && layout.value && video) {
    const time = player.currentTime
    // A freeze frame keeps zooming while the video is paused.
    if (needsRedraw || player.isPlaying || player.activeTimeEffect || time !== lastDrawnTime) {
      needsRedraw = false
      lastDrawnTime = time
      renderer.draw({
        video,
        scene: editor.sceneAt(time),
        layout: layout.value,
        overlay,
        introImage,
        introText: project.intro_text,
        endScreenImage,
        endScreen: project.end_screen,
        trim: editor.trim,
        timeSeconds: time,
        effects: renderedEffects.value,
        effectImages: effectImages.value,
        sceneTransition: sceneTransitionAt(project.effects, project.scenes, time),
        timeEffect: player.activeTimeEffect,
      })
    }
  }
  animationFrame = requestAnimationFrame(drawLoop)
}

// A seek finishes after the time changed: draw again once the new picture is there.
watch(
  () => player.videoElement,
  (video, previous) => {
    for (const event of ['seeked', 'loadeddata']) {
      previous?.removeEventListener(event, requestRedraw)
      video?.addEventListener(event, requestRedraw)
    }
  },
  { immediate: true },
)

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
  for (const event of ['seeked', 'loadeddata']) player.videoElement?.removeEventListener(event, requestRedraw)
})
</script>

<template>
  <div v-if="layout" class="vertical-preview">
    <div class="phone-area">
      <div class="phone-frame">
        <canvas ref="canvas" :width="layout.canvas_width" :height="layout.canvas_height" />
        <PreviewDragLayer :layout="layout" />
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
