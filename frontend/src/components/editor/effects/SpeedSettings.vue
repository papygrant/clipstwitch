<script setup lang="ts">
import type { SpeedEffect } from '@/domain/types'
import SliderField from '../fields/SliderField.vue'

const props = defineProps<{ effect: SpeedEffect }>()
const emit = defineEmits<{ change: [changes: Partial<SpeedEffect>] }>()

const PRESETS = [
  { label: 'Ralenti x0.5', factor: 0.5 },
  { label: 'Super ralenti x0.25', factor: 0.25 },
  { label: 'Accéléré x2', factor: 2 },
]

function describe(factor: number): string {
  if (factor === 1) return 'vitesse normale'
  return factor < 1 ? `ralenti x${factor}` : `accéléré x${factor}`
}
</script>

<template>
  <div class="presets">
    <button
      v-for="preset in PRESETS"
      :key="preset.factor"
      type="button"
      class="preset"
      :class="{ selected: preset.factor === props.effect.factor }"
      @click="emit('change', { factor: preset.factor })"
    >
      {{ preset.label }}
    </button>
  </div>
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
.presets {
  display: flex;
  flex-wrap: wrap;
  gap: 0.4rem;
  margin-bottom: 0.9rem;
}

.preset {
  padding: 0.3rem 0.6rem;
  border: 1px solid var(--border-subtle);
  border-radius: 6px;
  background: var(--surface-raised);
  color: inherit;
  font: inherit;
  font-size: 0.8rem;
  cursor: pointer;
}

.preset.selected {
  border-color: var(--twitch-purple);
}

.small {
  font-size: 0.8rem;
}
</style>
