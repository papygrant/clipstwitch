<script setup lang="ts">
import type { FlashEffect } from '@/domain/types'
import ColorField from '../fields/ColorField.vue'
import SliderField from '../fields/SliderField.vue'

const props = defineProps<{ effect: FlashEffect }>()
const emit = defineEmits<{ change: [changes: Partial<FlashEffect>] }>()
</script>

<template>
  <ColorField label="Couleur du flash" :model-value="props.effect.color" @update:model-value="emit('change', { color: $event })" />
  <SliderField
    label="Intensité"
    :model-value="props.effect.intensity"
    :min="0.1"
    :max="1"
    :step="0.05"
    :format="(value) => `${Math.round(value * 100)} %`"
    @update:model-value="emit('change', { intensity: $event })"
  />
</template>
