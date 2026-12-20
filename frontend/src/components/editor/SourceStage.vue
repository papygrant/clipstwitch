<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, ref } from 'vue'
import { aspectRatioOf } from '@/domain/geometry'
import { useEditorStore } from '@/stores/editorStore'
import { usePlayerStore } from '@/stores/playerStore'
import CropRectangle from './CropRectangle.vue'

const props = defineProps<{ videoUrl: string }>()

const editor = useEditorStore()
const player = usePlayerStore()
const stage = ref<HTMLElement | null>(null)
const video = ref<HTMLVideoElement | null>(null)

const currentScene = computed(() => editor.sceneAt(player.currentTime))
const layout = computed(() => editor.verticalLayout)
const sourceWidth = computed(() => editor.project?.source.width ?? 1920)
const sourceHeight = computed(() => editor.project?.source.height ?? 1080)
const EXTRA_CAPTURE_COLOR = '#ff9f1c'
const gameSlot = computed(() =>
  currentScene.value?.layout === 'split' ? layout.value?.game_slot : layout.value?.single_slot,
)

// Follow the playhead at display rate (the "timeupdate" event only fires a few times per second).
let animationFrame = 0
function followPlayhead(): void {
  if (video.value) player.currentTime = video.value.currentTime
  animationFrame = requestAnimationFrame(followPlayhead)
}

onMounted(() => {
  player.attach(video.value)
  animationFrame = requestAnimationFrame(followPlayhead)
})
onBeforeUnmount(() => {
  cancelAnimationFrame(animationFrame)
  player.attach(null)
})
</script>

<template>
  <!-- The stage takes the largest size that fits the space it is given, without distortion. -->
  <div class="stage-area">
    <div
      ref="stage"
      class="source-stage"
      :style="{ '--source-aspect-ratio': editor.sourceAspectRatio }"
    >
      <video
        ref="video"
        :src="props.videoUrl"
        preload="auto"
        playsinline
        @click="player.togglePlayback()"
        @play="player.isPlaying = true"
        @pause="player.isPlaying = false"
        @loadedmetadata="player.duration = video?.duration ?? 0"
      />
      <template v-if="currentScene && layout && gameSlot">
        <CropRectangle
          :rect="currentScene.game_crop"
          :label="currentScene.layout === 'split' ? 'Jeu' : 'Plein cadre'"
          color="#00c8af"
          :target-aspect-ratio="aspectRatioOf(gameSlot)"
          :source-aspect-ratio="editor.sourceAspectRatio"
          :source-width="sourceWidth"
          :source-height="sourceHeight"
          :reference-element="stage"
          @update:rect="editor.updateSceneCrop(currentScene.id, 'game_crop', $event)"
        />
        <CropRectangle
          v-if="currentScene.layout === 'split' && currentScene.cam_crop"
          :rect="currentScene.cam_crop"
          label="Cam"
          color="#9146ff"
          :target-aspect-ratio="aspectRatioOf(layout.cam_slot)"
          :source-aspect-ratio="editor.sourceAspectRatio"
          :source-width="sourceWidth"
          :source-height="sourceHeight"
          :reference-element="stage"
          @update:rect="editor.updateSceneCrop(currentScene.id, 'cam_crop', $event)"
        />
        <CropRectangle
          v-for="(capture, index) in currentScene.extra_captures"
          :key="capture.id"
          :rect="capture.source_crop"
          :label="`Capture ${index + 1}`"
          :color="EXTRA_CAPTURE_COLOR"
          :target-aspect-ratio="null"
          :source-aspect-ratio="editor.sourceAspectRatio"
          :source-width="sourceWidth"
          :source-height="sourceHeight"
          :reference-element="stage"
          @update:rect="editor.updateExtraCapture(currentScene.id, capture.id, { source_crop: $event })"
        />
      </template>
    </div>
  </div>
</template>

<style scoped>
.stage-area {
  flex: 1;
  min-height: 0;
  container-type: size;
  display: flex;
  justify-content: center;
  align-items: center;
}

.source-stage {
  position: relative;
  width: min(100cqw, 100cqh * var(--source-aspect-ratio));
  aspect-ratio: var(--source-aspect-ratio);
  background: #000;
  border-radius: 8px;
  overflow: hidden;
  user-select: none;
}

video {
  position: absolute;
  inset: 0;
  width: 100%;
  height: 100%;
  display: block;
}
</style>
