<script setup lang="ts">
import { ANIMATION_LABELS } from '@/domain/effects'
import type { StickerEffect, TextEffect } from '@/domain/types'
import ChoiceField from '../fields/ChoiceField.vue'
import SliderField from '../fields/SliderField.vue'

type Placement = Pick<TextEffect | StickerEffect, 'center_x' | 'center_y' | 'animation'>

const props = defineProps<{ effect: Placement }>()
const emit = defineEmits<{ change: [changes: Partial<Placement>] }>()

const POSITIONS = [
  { label: 'En haut', center_y: 0.18 },
  { label: 'Au milieu', center_y: 0.5 },
  { label: 'En bas', center_y: 0.72 },
]
const percent = (fraction: number) => `${Math.round(fraction * 100)} %`
</script>

<template>
  <ChoiceField label="Apparition" :model-value="props.effect.animation" :options="ANIMATION_LABELS" @update:model-value="emit('change', { animation: $event })" />
  <div class="positions">
    <button
      v-for="position in POSITIONS"
      :key="position.label"
      type="button"
      class="position"
      @click="emit('change', { center_x: 0.5, center_y: position.center_y })"
    >
      {{ position.label }}
    </button>
  </div>
  <SliderField
    label="Hauteur"
    :model-value="props.effect.center_y"
    :min="0"
    :max="1"
    :step="0.01"
    :format="percent"
    @update:model-value="emit('change', { center_y: $event })"
  />
  <SliderField
    label="Gauche / droite"
    :model-value="props.effect.center_x"
    :min="0"
    :max="1"
    :step="0.01"
    :format="percent"
    @update:model-value="emit('change', { center_x: $event })"
  />
</template>

<style scoped>
.positions {
  display: flex;
  gap: 0.4rem;
  margin-bottom: 0.9rem;
}

.position {
  padding: 0.3rem 0.6rem;
  border: 1px solid var(--border-subtle);
  border-radius: 6px;
  background: var(--surface-raised);
  color: inherit;
  font: inherit;
  font-size: 0.8rem;
  cursor: pointer;
}
</style>
