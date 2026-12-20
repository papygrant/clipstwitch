<script setup lang="ts">
import { computed, ref } from 'vue'
import { assignTimelineRows, describeEffect } from '@/domain/effects'
import type { Effect } from '@/domain/types'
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

const EFFECT_ROW_HEIGHT_PX = 16
const effectRows = computed(() => assignTimelineRows(editor.project?.effects ?? []))
const effectRowCount = computed(() => Math.max(1, ...[...effectRows.value.values()].map((row) => row + 1)))

/** Select an effect, and let it be dragged along the timeline to change its start. */
function startDraggingEffect(event: PointerEvent, effect: Effect): void {
  event.stopPropagation()
  editor.selectEffect(effect.id)
  const bounds = track.value?.getBoundingClientRect()
  if (!bounds) return
  const startX = event.clientX
  const initialStart = effect.start_seconds
  let moved = false
  const onMove = (moveEvent: PointerEvent) => {
    const deltaSeconds = ((moveEvent.clientX - startX) / bounds.width) * duration.value
    if (!moved && Math.abs(moveEvent.clientX - startX) < 3) return
    moved = true
    const start = Math.min(Math.max(initialStart + deltaSeconds, 0), duration.value - effect.duration_seconds)
    editor.updateEffect(effect.id, { start_seconds: Math.max(start, 0) })
  }
  window.addEventListener('pointermove', onMove)
  window.addEventListener(
    'pointerup',
    () => {
      window.removeEventListener('pointermove', onMove)
      if (!moved) player.seek(effect.start_seconds)
    },
    { once: true },
  )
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
    <div
      v-if="editor.project.effects.length"
      class="track effects-track"
      :style="{ height: `${effectRowCount * EFFECT_ROW_HEIGHT_PX + 4}px` }"
    >
      <div
        v-for="effect in editor.project.effects"
        :key="effect.id"
        class="effect-block"
        :class="[describeEffect(effect.kind).family, { selected: effect.id === editor.selectedEffectId }]"
        :style="{
          left: percent(effect.start_seconds),
          width: percent(effect.duration_seconds),
          top: `${2 + (effectRows.get(effect.id) ?? 0) * EFFECT_ROW_HEIGHT_PX}px`,
        }"
        :title="`${describeEffect(effect.kind).label} (glisser pour déplacer)`"
        @pointerdown="startDraggingEffect($event, effect)"
      >
        <i :class="describeEffect(effect.kind).icon" />
      </div>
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

.effects-track {
  margin-top: 6px;
}

.effect-block {
  position: absolute;
  height: 14px;
  min-width: 14px;
  display: flex;
  align-items: center;
  padding: 0 3px;
  border-radius: 4px;
  font-size: 0.6rem;
  cursor: grab;
  overflow: hidden;
  box-sizing: border-box;
}

.effect-block.image {
  background: #2f80ed;
}

.effect-block.screen {
  background: #f2994a;
}

.effect-block.overlay {
  background: #bb6bd9;
}

.effect-block.sound {
  background: #27ae60;
}

.effect-block.time {
  background: #eb5757;
}

.effect-block.selected {
  outline: 2px solid #fff;
  outline-offset: -1px;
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
