<script setup lang="ts">
import ToggleSwitch from 'primevue/toggleswitch'
import type { InstantReplayEffect } from '@/domain/types'
import PresetButtons from '../fields/PresetButtons.vue'
import SliderField from '../fields/SliderField.vue'

const props = defineProps<{ effect: InstantReplayEffect }>()
const emit = defineEmits<{ change: [changes: Partial<InstantReplayEffect>] }>()

const PRESETS = [
  { label: 'Ralenti x0.5', speed: 0.5 },
  { label: 'Super ralenti x0.25', speed: 0.25 },
  { label: 'Vitesse normale', speed: 1 },
] as const
const describeSpeed = (speed: number) => (speed >= 1 ? 'Vitesse normale' : `Ralenti x${speed}`)
</script>

<template>
  <PresetButtons
    :presets="PRESETS"
    :is-selected="(preset) => preset.speed === props.effect.replay_speed"
    @pick="emit('change', { replay_speed: $event.speed })"
  />
  <SliderField
    label="Vitesse du replay"
    :model-value="props.effect.replay_speed"
    :min="0.25"
    :max="1"
    :step="0.05"
    :format="describeSpeed"
    @update:model-value="emit('change', { replay_speed: $event })"
  />
  <div class="field-row">
    <label>Retour en arrière rapide avant le replay</label>
    <ToggleSwitch :model-value="props.effect.show_rewind" @update:model-value="emit('change', { show_rewind: $event })" />
  </div>
  <div class="field-row">
    <label>Afficher « REPLAY »</label>
    <ToggleSwitch :model-value="props.effect.show_label" @update:model-value="emit('change', { show_label: $event })" />
  </div>
  <p class="muted small">Choisis le moment avec le début et la durée (8 s au plus). Une fois joué, il rejoue aussitôt : la vidéo s'allonge.</p>
</template>

<style scoped>
.small {
  font-size: 0.8rem;
}
</style>
