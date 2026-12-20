<script setup lang="ts">
import type { ShakeEffect } from '@/domain/types'
import SliderField from '../fields/SliderField.vue'

const props = defineProps<{ effect: ShakeEffect }>()
const emit = defineEmits<{ change: [changes: Partial<ShakeEffect>] }>()
</script>

<template>
  <SliderField
    label="Force"
    :model-value="props.effect.intensity"
    :min="1"
    :max="10"
    :format="(value) => `${value} / 10`"
    @update:model-value="emit('change', { intensity: $event })"
  />
</template>
