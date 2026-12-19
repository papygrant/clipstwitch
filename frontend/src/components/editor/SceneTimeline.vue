<script setup lang="ts">
import { computed, ref } from 'vue'
import { useEditorStore } from '@/stores/editorStore'
import { usePlayerStore } from '@/stores/playerStore'

const editor = useEditorStore()
const player = usePlayerStore()
const track = ref<HTMLElement | null>(null)

const duration = computed(() => editor.project?.source.duration_seconds ?? 1)
const currentSceneId = computed(() => editor.sceneAt(player.currentTime)?.id)

function percent(seconds: number): string {
  return `${(seconds / duration.value) * 100}%`
}

function seekFromPointer(event: PointerEvent): void {
  const bounds = track.value?.getBoundingClientRect()
  if (!bounds) return
  player.seek(((event.clientX - bounds.left) / bounds.width) * duration.value)
}

function startScrubbing(event: PointerEvent): void {
  seekFromPointer(event)
  const onMove = (moveEvent: PointerEvent) => seekFromPointer(moveEvent)
  window.addEventListener('pointermove', onMove)
  window.addEventListener('pointerup', () => window.removeEventListener('pointermove', onMove), { once: true })
}
</script>

<template>
  <div v-if="editor.project" ref="track" class="timeline" @pointerdown="startScrubbing">
    <div class="track scenes-track">
      <div
        v-for="(scene, index) in editor.project.scenes"
        :key="scene.id"
        class="scene-block"
        :class="[scene.layout, { active: scene.id === currentSceneId }]"
        :style="{ left: percent(scene.start_seconds), width: percent(scene.end_seconds - scene.start_seconds) }"
        :title="scene.layout === 'split' ? 'Cam + jeu' : 'Plein cadre'"
      >
        <i :class="scene.layout === 'split' ? 'pi pi-user' : 'pi pi-desktop'" />
        <span>{{ index + 1 }}</span>
      </div>
    </div>
    <div class="track cues-track">
      <div
        v-for="cue in editor.project.subtitles"
        :key="cue.id"
        class="cue-block"
        :style="{ left: percent(cue.start_seconds), width: percent(cue.end_seconds - cue.start_seconds) }"
        :title="cue.text"
      />
    </div>
    <div class="playhead" :style="{ left: percent(player.currentTime) }" />
  </div>
</template>

<style scoped>
.timeline {
  position: relative;
  padding: 0.4rem 0;
  cursor: pointer;
  user-select: none;
  touch-action: none;
}

.track {
  position: relative;
  background: var(--surface-raised);
  border-radius: 6px;
}

.scenes-track {
  height: 38px;
}

.cues-track {
  height: 12px;
  margin-top: 6px;
}

.scene-block {
  position: absolute;
  top: 0;
  bottom: 0;
  display: flex;
  align-items: center;
  gap: 0.35rem;
  padding: 0 0.5rem;
  border: 2px solid var(--twitch-dark);
  border-radius: 6px;
  font-size: 0.8rem;
  overflow: hidden;
}

.scene-block.split {
  background: #5c16c5;
}

.scene-block.single {
  background: #3a3a44;
}

.scene-block.active {
  outline: 2px solid #fff;
  outline-offset: -2px;
}

.cue-block {
  position: absolute;
  top: 0;
  bottom: 0;
  background: #00c8af;
  border-radius: 3px;
  border-right: 1px solid var(--twitch-dark);
}

.playhead {
  position: absolute;
  top: 0;
  bottom: 0;
  width: 2px;
  background: #ff4f4f;
  pointer-events: none;
}
</style>
