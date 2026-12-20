<script setup lang="ts">
import { ZOOM_TARGET_LABELS } from '@/domain/effects'
import type { ZoomEffect, ZoomMotion } from '@/domain/types'
import ChoiceField from '../fields/ChoiceField.vue'
import SliderField from '../fields/SliderField.vue'

const props = defineProps<{ effect: ZoomEffect }>()
const emit = defineEmits<{ change: [changes: Partial<ZoomEffect>] }>()

const MOTION_LABELS: Record<ZoomMotion, string> = { punch: "D'un coup", progressive: 'Progressif' }
const percent = (fraction: number) => `${Math.round(fraction * 100)} %`
</script>

<template>
  <ChoiceField label="Zoom sur" :model-value="props.effect.target" :options="ZOOM_TARGET_LABELS" @update:model-value="emit('change', { target: $event })" />
  <ChoiceField label="Mouvement" :model-value="props.effect.motion" :options="MOTION_LABELS" @update:model-value="emit('change', { motion: $event })" />
  <SliderField
    label="Force du zoom"
    :model-value="props.effect.zoom_factor"
    :min="1.05"
    :max="2.5"
    :step="0.05"
    :format="(value) => `x${value.toFixed(2)}`"
    @update:model-value="emit('change', { zoom_factor: $event })"
  />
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
