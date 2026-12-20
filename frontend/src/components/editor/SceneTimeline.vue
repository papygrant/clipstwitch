<script setup lang="ts">
import { computed, ref } from 'vue'
import { assignTimelineRows, describeEffect, sourceSpan } from '@/domain/effects'
import { withTrimEnd, withTrimStart } from '@/domain/trim'
import type { Effect } from '@/domain/types'
import { usePointerDrag } from '@/composables/usePointerDrag'
import { useEditorStore } from '@/stores/editorStore'
import { usePlayerStore } from '@/stores/playerStore'

const editor = useEditorStore()
const player = usePlayerStore()
const track = ref<HTMLElement | null>(null)
// Drags are measured against the whole timeline, and applied once per displayed frame.
const drag = usePointerDrag(() => track.value)

const duration = computed(() => editor.project?.source.duration_seconds ?? 1)
const currentSceneId = computed(() => editor.sceneAt(player.currentTime)?.id)

function percent(seconds: number): string {
  return `${(seconds / duration.value) * 100}%`
}

const EFFECT_ROW_HEIGHT_PX = 16
const MOMENT_BLOCK_WIDTH_PX = 18
const effectRows = computed(() => assignTimelineRows(editor.project?.effects ?? []))
const effectRowCount = computed(() => Math.max(1, ...[...effectRows.value.values()].map((row) => row + 1)))

/** Select an effect, and let it be dragged along the timeline to change its start. */
function startDraggingEffect(event: PointerEvent, effect: Effect): void {
  editor.selectEffect(effect.id)
  const initialStart = effect.start_seconds
  let moved = false
  drag.start(
    event,
    ({ deltaX }) => {
      moved = true
      const start = initialStart + deltaX * duration.value
      editor.updateEffect(effect.id, {
        start_seconds: Math.max(Math.min(start, duration.value - Math.max(sourceSpan(effect), 0.1)), 0),
      })
    },
    () => {
      if (!moved) player.seek(effect.start_seconds)
    },
  )
}

/** The white handles move the start and the end of the exported part. */
function startDraggingTrim(event: PointerEvent, edge: 'start' | 'end'): void {
  const initial = edge === 'start' ? editor.trim.start : editor.trim.end
  drag.start(event, ({ deltaX }) => {
    const seconds = initial + deltaX * duration.value
    const trim = editor.project!.trim
    editor.setTrim(
      edge === 'start' ? withTrimStart(trim, seconds, duration.value) : withTrimEnd(trim, seconds, duration.value),
    )
    player.seek(edge === 'start' ? editor.trim.start : editor.trim.end)
  })
}

function startScrubbing(event: PointerEvent): void {
  const bounds = track.value?.getBoundingClientRect()
  if (!bounds) return
  const startTime = ((event.clientX - bounds.left) / bounds.width) * duration.value
  player.seek(startTime)
  drag.start(event, ({ deltaX }) => player.seek(startTime + deltaX * duration.value))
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
          // A freeze frame is a moment (a pause added there), not a part of the clip.
          width: sourceSpan(effect) > 0 ? percent(sourceSpan(effect)) : `${MOMENT_BLOCK_WIDTH_PX}px`,
          top: `${2 + (effectRows.get(effect.id) ?? 0) * EFFECT_ROW_HEIGHT_PX}px`,
        }"
        :title="`${describeEffect(effect.kind).label} (glisser pour déplacer)`"
        @pointerdown="startDraggingEffect($event, effect)"
      >
        <i :class="describeEffect(effect.kind).icon" />
      </div>
    </div>
    <!-- Outside the trim: darkened, not exported. -->
    <div class="trim-shade" :style="{ left: 0, width: percent(editor.trim.start) }" />
    <div class="trim-shade" :style="{ left: percent(editor.trim.end), right: 0 }" />
    <div
      class="trim-handle start"
      :style="{ left: percent(editor.trim.start) }"
      title="Début du clip (glisser)"
      @pointerdown="startDraggingTrim($event, 'start')"
    />
    <div
      class="trim-handle end"
      :style="{ left: percent(editor.trim.end) }"
      title="Fin du clip (glisser)"
      @pointerdown="startDraggingTrim($event, 'end')"
    />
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

.trim-shade {
  position: absolute;
  top: 0;
  bottom: 0;
  background: rgb(0 0 0 / 62%);
  pointer-events: none;
}

.trim-handle {
  position: absolute;
  top: 0;
  bottom: 0;
  width: 10px;
  margin-left: -5px;
  background: #fff;
  border-radius: 4px;
  cursor: ew-resize;
  z-index: 1;
  box-shadow: 0 0 6px rgb(0 0 0 / 60%);
  transition: transform 0.12s ease;
}

.trim-handle:hover {
  transform: scaleX(1.4);
}

.trim-handle.start {
  border-radius: 4px 0 0 4px;
}

.trim-handle.end {
  border-radius: 0 4px 4px 0;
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
