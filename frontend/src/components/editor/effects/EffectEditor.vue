<script setup lang="ts">
import { computed, type Component } from 'vue'
import Button from 'primevue/button'
import { describeEffect } from '@/domain/effects'
import { formatTime } from '@/domain/formatTime'
import type { Effect, EffectKind } from '@/domain/types'
import { useEditorStore } from '@/stores/editorStore'
import { usePlayerStore } from '@/stores/playerStore'
import SliderField from '../fields/SliderField.vue'
import ColorFilterSettings from './ColorFilterSettings.vue'
import DramaticSettings from './DramaticSettings.vue'
import FadeSettings from './FadeSettings.vue'
import FlashSettings from './FlashSettings.vue'
import FreezeFrameSettings from './FreezeFrameSettings.vue'
import InstantReplaySettings from './InstantReplaySettings.vue'
import ShakeSettings from './ShakeSettings.vue'
import SoundSettings from './SoundSettings.vue'
import SpeedSettings from './SpeedSettings.vue'
import StickerSettings from './StickerSettings.vue'
import TextSettings from './TextSettings.vue'
import TransitionSettings from './TransitionSettings.vue'
import ZoomSettings from './ZoomSettings.vue'

/** The settings specific to each kind of effect (the zap has none). */
const SETTINGS_BY_KIND: Partial<Record<EffectKind, Component>> = {
  zoom: ZoomSettings,
  flash: FlashSettings,
  shake: ShakeSettings,
  color_filter: ColorFilterSettings,
  fade: FadeSettings,
  transition: TransitionSettings,
  text: TextSettings,
  sticker: StickerSettings,
  sound: SoundSettings,
  speed: SpeedSettings,
  freeze: FreezeFrameSettings,
  dramatic: DramaticSettings,
  replay: InstantReplaySettings,
}

const LONGEST_DURATION_SECONDS = 15

const props = defineProps<{ effect: Effect }>()
const editor = useEditorStore()
const player = usePlayerStore()

const description = computed(() => describeEffect(props.effect.kind))
const videoDuration = computed(() => editor.project?.source.duration_seconds ?? 1)
// A freeze frame adds its duration to the video: only the other effects must end with the clip.
const maximumDuration = computed(() => {
  const kindMaximum = description.value.maximumDuration ?? LONGEST_DURATION_SECONDS
  if (description.value.addsTime) return kindMaximum
  return Math.min(kindMaximum, Math.max(0.1, videoDuration.value - props.effect.start_seconds))
})

function change(changes: Partial<Effect>): void {
  editor.updateEffect(props.effect.id, changes)
}

function moveToPlayhead(): void {
  const start = Math.min(player.currentTime, videoDuration.value - 0.1)
  const duration = description.value.addsTime
    ? props.effect.duration_seconds
    : Math.min(props.effect.duration_seconds, videoDuration.value - start)
  change({ start_seconds: start, duration_seconds: duration })
}

function replay(): void {
  player.seek(Math.max(props.effect.start_seconds - 0.5, 0))
  if (player.videoElement?.paused) player.togglePlayback()
}
</script>

<template>
  <div class="effect-editor">
    <header class="editor-header">
      <i :class="description.icon" />
      <strong>{{ description.label }}</strong>
      <span class="spacer" />
      <Button icon="pi pi-replay" text rounded size="small" aria-label="Revoir" v-tooltip.bottom="'Revoir'" @click="replay" />
      <Button
        icon="pi pi-trash"
        text
        rounded
        size="small"
        severity="danger"
        aria-label="Supprimer l'effet"
        v-tooltip.bottom="'Supprimer l’effet'"
        @click="editor.removeEffect(props.effect.id)"
      />
    </header>

    <div class="field-row">
      <label>Début : {{ formatTime(props.effect.start_seconds) }}</label>
      <Button label="Placer au curseur" icon="pi pi-map-marker" size="small" severity="secondary" @click="moveToPlayhead" />
    </div>
    <SliderField
      :label="description.addsTime ? 'Durée de l’arrêt' : 'Durée'"
      :model-value="Math.min(props.effect.duration_seconds, maximumDuration)"
      :min="0.1"
      :max="maximumDuration"
      :step="0.05"
      :format="(value) => `${value.toFixed(2)} s`"
      @update:model-value="change({ duration_seconds: $event })"
    />

    <component :is="SETTINGS_BY_KIND[props.effect.kind]" v-if="SETTINGS_BY_KIND[props.effect.kind]" :effect="props.effect" @change="change" />
  </div>
</template>

<style scoped>
.effect-editor {
  padding: 0.75rem;
  border: 1px solid var(--twitch-purple);
  border-radius: 10px;
}

.editor-header {
  display: flex;
  align-items: center;
  gap: 0.5rem;
  margin-bottom: 0.75rem;
}

.spacer {
  flex: 1;
}
</style>
