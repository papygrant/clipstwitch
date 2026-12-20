<script setup lang="ts">
import { computed, ref } from 'vue'
import Button from 'primevue/button'
import {
  EFFECT_CATALOG,
  SCENE_CUT_TRANSITIONS,
  createEffect,
  describeEffect,
  nearestSceneCut,
  sceneCutTimes,
  transitionsAtSceneCuts,
  type SceneCutTransition,
} from '@/domain/effects'
import { formatTime } from '@/domain/formatTime'
import type { Effect, EffectKind } from '@/domain/types'
import { newShortId, useEditorStore } from '@/stores/editorStore'
import { usePlayerStore } from '@/stores/playerStore'
import ChoiceField from '../fields/ChoiceField.vue'
import EffectEditor from './EffectEditor.vue'

const editor = useEditorStore()
const player = usePlayerStore()

const TRANSITION_LABELS = Object.fromEntries(
  Object.entries(SCENE_CUT_TRANSITIONS).map(([choice, transition]) => [choice, transition.label]),
) as Record<SceneCutTransition, string>
const transitionChoice = ref<SceneCutTransition>('crossfade')

const project = computed(() => editor.project!)
const videoDuration = computed(() => project.value.source.duration_seconds)
const sceneCutCount = computed(() => sceneCutTimes(project.value.scenes).length)

function isAvailable(kind: EffectKind): boolean {
  return kind !== 'transition' || sceneCutCount.value > 0
}

function addEffect(kind: EffectKind): void {
  // A scene transition goes on the scene cut closest to the cursor, centred on it.
  const cut = kind === 'transition' ? nearestSceneCut(project.value.scenes, player.currentTime) : null
  const start = cut === null ? player.currentTime : cut - describeEffect(kind).defaultDuration / 2
  editor.addEffects([createEffect(kind, start, videoDuration.value, newShortId)])
}

/** An effect at the start or at the end of the exported part of the clip. */
function addAtEdge(kind: EffectKind, edge: 'start' | 'end', settings: Partial<Effect> = {}): void {
  const duration = describeEffect(kind).defaultDuration
  const start = edge === 'start' ? editor.trim.start : editor.trim.end - duration
  editor.addEffects([{ ...createEffect(kind, start, videoDuration.value, newShortId), ...settings } as Effect])
}

function addTransitions(): void {
  editor.addEffects(
    transitionsAtSceneCuts(
      transitionChoice.value,
      project.value.scenes,
      project.value.effects,
      project.value.source.duration_seconds,
      newShortId,
    ),
  )
}

function selectAndSeek(effectId: string, startSeconds: number): void {
  editor.selectEffect(effectId)
  player.seek(startSeconds)
}
</script>

<template>
  <div v-if="editor.project" class="effects-panel">
    <h3 class="section-title">Ajouter un effet au curseur</h3>
    <p class="playhead-time muted"><i class="pi pi-map-marker" /> Curseur à {{ formatTime(player.currentTime) }}</p>
    <div class="catalog">
      <button
        v-for="description in EFFECT_CATALOG"
        :key="description.kind"
        type="button"
        class="catalog-item"
        :title="isAvailable(description.kind) ? description.hint : 'Il faut au moins deux scènes : coupe d’abord le clip en scènes.'"
        :disabled="!isAvailable(description.kind)"
        @click="addEffect(description.kind)"
      >
        <i :class="description.icon" />
        <span>{{ description.label }}</span>
      </button>
    </div>
    <div class="edge-buttons">
      <Button label="Zap d'arrivée" icon="pi pi-bolt" size="small" v-tooltip.top="'Au début de la vidéo'" @click="addAtEdge('zap', 'start')" />
      <Button
        label="Ouverture au noir"
        icon="pi pi-sign-in"
        size="small"
        severity="secondary"
        v-tooltip.top="'Au début de la vidéo'"
        @click="addAtEdge('fade', 'start', { mode: 'fade_in' })"
      />
      <Button
        label="Fondu au noir"
        icon="pi pi-sign-out"
        size="small"
        severity="secondary"
        v-tooltip.top="'À la fin de la vidéo'"
        @click="addAtEdge('fade', 'end', { mode: 'fade_out' })"
      />
    </div>

    <h3 class="section-title">Transitions entre les scènes</h3>
    <p v-if="sceneCutCount === 0" class="muted small">Le clip n'a qu'une scène : coupe-le d'abord en scènes.</p>
    <template v-else>
      <ChoiceField v-model="transitionChoice" label="Transition" :options="TRANSITION_LABELS" />
      <Button
        :label="sceneCutCount === 1 ? 'Ajouter au changement de scène' : `Ajouter aux ${sceneCutCount} changements de scène`"
        icon="pi pi-arrows-h"
        size="small"
        severity="secondary"
        class="full-width transitions-button"
        @click="addTransitions"
      />
    </template>

    <h3 class="section-title">Effets du clip ({{ project.effects.length }})</h3>
    <p v-if="project.effects.length === 0" class="muted small">
      Aucun effet. Place le curseur au bon moment, puis choisis un effet ci-dessus.
    </p>
    <ul class="effect-list">
      <li v-for="effect in project.effects" :key="effect.id">
        <button
          type="button"
          class="effect-row"
          :class="{ selected: effect.id === editor.selectedEffectId }"
          @click="selectAndSeek(effect.id, effect.start_seconds)"
        >
          <i :class="describeEffect(effect.kind).icon" />
          <span class="effect-name">
            {{ describeEffect(effect.kind).label }}
            <small v-if="effect.kind === 'text'" class="muted">« {{ effect.text }} »</small>
          </span>
          <small class="muted">{{ formatTime(effect.start_seconds) }}</small>
        </button>
        <EffectEditor v-if="effect.id === editor.selectedEffectId" :effect="effect" />
      </li>
    </ul>
  </div>
</template>

<style scoped>
.section-title {
  margin: 0.5rem 0 0.9rem;
}

.section-title:not(:first-child) {
  margin-top: 1.5rem;
}

.playhead-time {
  margin: -0.5rem 0 0.7rem;
  font-size: 0.85rem;
  font-variant-numeric: tabular-nums;
  white-space: nowrap;
}

.catalog {
  display: grid;
  grid-template-columns: repeat(2, 1fr);
  gap: 0.4rem;
  margin-bottom: 0.6rem;
}

.catalog-item {
  display: flex;
  align-items: center;
  gap: 0.5rem;
  padding: 0.5rem 0.6rem;
  border: 1px solid var(--border-subtle);
  border-radius: 8px;
  background: var(--surface-raised);
  color: inherit;
  font: inherit;
  font-size: 0.85rem;
  cursor: pointer;
  text-align: left;
}

.catalog-item:hover:not(:disabled) {
  border-color: var(--twitch-purple);
}

.catalog-item:disabled {
  opacity: 0.45;
  cursor: not-allowed;
}

.edge-buttons {
  display: flex;
  flex-wrap: wrap;
  gap: 0.4rem;
}

.full-width {
  width: 100%;
}

.transitions-button {
  margin-top: 0.6rem;
}

.effect-list {
  list-style: none;
  margin: 0;
  padding: 0;
  display: flex;
  flex-direction: column;
  gap: 0.4rem;
}

.effect-row {
  display: flex;
  align-items: center;
  gap: 0.6rem;
  width: 100%;
  padding: 0.5rem 0.6rem;
  border: 1px solid var(--border-subtle);
  border-radius: 8px;
  background: transparent;
  color: inherit;
  font: inherit;
  cursor: pointer;
  text-align: left;
}

.effect-row.selected {
  border-color: var(--twitch-purple);
  background: var(--surface-raised);
}

.effect-name {
  flex: 1;
  display: flex;
  flex-direction: column;
}

.small {
  font-size: 0.8rem;
}
</style>
