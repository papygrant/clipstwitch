<script setup lang="ts">
import type { SpeedEffect } from '@/domain/types'
import PresetButtons from '../fields/PresetButtons.vue'
import SliderField from '../fields/SliderField.vue'

const props = defineProps<{ effect: SpeedEffect }>()
const emit = defineEmits<{ change: [changes: Partial<SpeedEffect>] }>()

const PRESETS = [
  { label: 'Ralenti x0.5', factor: 0.5 },
  { label: 'Super ralenti x0.25', factor: 0.25 },
  { label: 'Accéléré x2', factor: 2 },
] as const

function describe(factor: number): string {
  if (factor === 1) return 'vitesse normale'
  return factor < 1 ? `ralenti x${factor}` : `accéléré x${factor}`
}
</script>

<template>
  <PresetButtons
    :presets="PRESETS"
    :is-selected="(preset) => preset.factor === props.effect.factor"
    @pick="emit('change', { factor: $event.factor })"
  />
  <SliderField
    label="Vitesse"
    :model-value="props.effect.factor"
    :min="0.25"
    :max="4"
    :step="0.25"
    :format="describe"
    @update:model-value="emit('change', { factor: $event })"
  />
  <p class="muted small">Le son suit la vitesse. La durée est celle du passage dans le clip d'origine.</p>
</template>

<style scoped>
.small {
  font-size: 0.8rem;
}
</style>
