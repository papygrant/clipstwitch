<script setup lang="ts" generic="Value extends string">
import Select from 'primevue/select'
import SelectButton from 'primevue/selectbutton'

/** A choice between named options: buttons when there are a few, a drop-down list otherwise. */
const props = defineProps<{ label: string; modelValue: Value; options: Record<Value, string> }>()
const emit = defineEmits<{ 'update:modelValue': [value: Value] }>()

const MAXIMUM_BUTTONS = 3
const choices = Object.entries(props.options).map(([value, label]) => ({ value, label }))
</script>

<template>
  <div class="field">
    <label>{{ props.label }}</label>
    <SelectButton
      v-if="choices.length <= MAXIMUM_BUTTONS"
      :model-value="props.modelValue"
      :options="choices"
      option-label="label"
      option-value="value"
      :allow-empty="false"
      size="small"
      @update:model-value="emit('update:modelValue', $event as Value)"
    />
    <Select
      v-else
      :model-value="props.modelValue"
      :options="choices"
      option-label="label"
      option-value="value"
      size="small"
      @update:model-value="emit('update:modelValue', $event as Value)"
    />
  </div>
</template>
