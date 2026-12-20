<script setup lang="ts">
import Slider from 'primevue/slider'

const props = withDefaults(
  defineProps<{
    label: string
    modelValue: number
    min: number
    max: number
    step?: number
    /** How the value is shown next to the label. */
    format?: (value: number) => string
  }>(),
  { step: 1, format: (value: number) => String(value) },
)
const emit = defineEmits<{ 'update:modelValue': [value: number] }>()
</script>

<template>
  <div class="field">
    <label>{{ props.label }} : {{ props.format(props.modelValue) }}</label>
    <Slider
      :model-value="props.modelValue"
      :min="props.min"
      :max="props.max"
      :step="props.step"
      @update:model-value="emit('update:modelValue', $event as number)"
    />
  </div>
</template>
