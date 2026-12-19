<script setup lang="ts">
import Button from 'primevue/button'
import { formatTime } from '@/domain/formatTime'
import { useEditorStore } from '@/stores/editorStore'
import { usePlayerStore } from '@/stores/playerStore'

const editor = useEditorStore()
const player = usePlayerStore()

function frameRate(): number {
  return editor.project?.source.frame_rate ?? 30
}
</script>

<template>
  <div class="playback-controls">
    <Button icon="pi pi-step-backward" text v-tooltip.top="'Image précédente'" @click="player.stepFrames(-1, frameRate())" />
    <Button
      :icon="player.isPlaying ? 'pi pi-pause' : 'pi pi-play'"
      rounded
      :aria-label="player.isPlaying ? 'Pause' : 'Lecture'"
      @click="player.togglePlayback()"
    />
    <Button icon="pi pi-step-forward" text v-tooltip.top="'Image suivante'" @click="player.stepFrames(1, frameRate())" />
    <span class="time">{{ formatTime(player.currentTime) }} / {{ formatTime(player.duration) }}</span>
    <span class="spacer" />
    <Button
      label="Couper la scène ici"
      icon="pi pi-th-large"
      severity="secondary"
      v-tooltip.top="'Crée une nouvelle scène à partir de cet instant (quand la cam change de place)'"
      @click="editor.splitAt(player.currentTime)"
    />
  </div>
</template>

<style scoped>
.playback-controls {
  display: flex;
  align-items: center;
  gap: 0.5rem;
  margin: 0.75rem 0;
}

.time {
  font-variant-numeric: tabular-nums;
  margin-left: 0.5rem;
}

.spacer {
  flex: 1;
}
</style>
