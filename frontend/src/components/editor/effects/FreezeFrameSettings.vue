<script setup lang="ts">
import { ZOOM_TARGET_LABELS } from '@/domain/effects'
import type { FreezeFrameEffect } from '@/domain/types'
import ChoiceField from '../fields/ChoiceField.vue'
import SliderField from '../fields/SliderField.vue'

const props = defineProps<{ effect: FreezeFrameEffect }>()
const emit = defineEmits<{ change: [changes: Partial<FreezeFrameEffect>] }>()

const percent = (fraction: number) => `${Math.round(fraction * 100)} %`
const describeZoom = (factor: number) => (factor < 1.05 ? 'Sans zoom' : `x${factor.toFixed(2)}`)
</script>

<template>
  <SliderField
    label="Zoom pendant l'arrêt"
    :model-value="props.effect.zoom_factor"
    :min="1"
    :max="2.5"
    :step="0.05"
    :format="describeZoom"
    @update:model-value="emit('change', { zoom_factor: $event })"
  />
  <template v-if="props.effect.zoom_factor >= 1.05">
    <ChoiceField label="Zoom sur" :model-value="props.effect.target" :options="ZOOM_TARGET_LABELS" @update:model-value="emit('change', { target: $event })" />
    <SliderField
      label="Point visé, gauche / droite"
      :model-value="props.effect.center_x"
      :min="0"
      :max="1"
      :step="0.01"
      :format="percent"
      @update:model-value="emit('change', { center_x: $event })"
    />
    <SliderField
      label="Point visé, haut / bas"
      :model-value="props.effect.center_y"
      :min="0"
      :max="1"
      :step="0.01"
      :format="percent"
      @update:model-value="emit('change', { center_y: $event })"
    />
  </template>
  <p class="muted small">L'image se fige au début de l'effet, puis la vidéo repart. La vidéo s'allonge de la durée de l'arrêt.</p>
</template>

<style scoped>
.small {
  font-size: 0.8rem;
}
</style>
