<script setup lang="ts">
import ColorPicker from 'primevue/colorpicker'

/** A colour stored as "#RRGGBB" (PrimeVue's picker works without the "#"). */
const props = defineProps<{ label: string; modelValue: string }>()
const emit = defineEmits<{ 'update:modelValue': [value: string] }>()

function emitWithHash(hex: string): void {
  emit('update:modelValue', hex.startsWith('#') ? hex : `#${hex}`)
}
</script>

<template>
  <div class="field-row">
    <label>{{ props.label }}</label>
    <ColorPicker :model-value="props.modelValue.slice(1)" @update:model-value="emitWithHash($event as string)" />
  </div>
</template>
