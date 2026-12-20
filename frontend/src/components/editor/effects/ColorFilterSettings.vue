<script setup lang="ts">
import { COLOR_FILTER_LABELS } from '@/domain/effects'
import type { ColorFilterEffect } from '@/domain/types'
import ChoiceField from '../fields/ChoiceField.vue'

const props = defineProps<{ effect: ColorFilterEffect }>()
const emit = defineEmits<{ change: [changes: Partial<ColorFilterEffect>] }>()
</script>

<template>
  <ChoiceField
    label="Filtre"
    :model-value="props.effect.color_filter"
    :options="COLOR_FILTER_LABELS"
    @update:model-value="emit('change', { color_filter: $event })"
  />
</template>
