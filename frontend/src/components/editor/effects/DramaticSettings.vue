<script setup lang="ts">
import { COLOR_FILTER_LABELS, ZOOM_TARGET_LABELS } from '@/domain/effects'
import type { DramaticEffect } from '@/domain/types'
import ChoiceField from '../fields/ChoiceField.vue'
import SliderField from '../fields/SliderField.vue'

const props = defineProps<{ effect: DramaticEffect }>()
const emit = defineEmits<{ change: [changes: Partial<DramaticEffect>] }>()

const describeSpeed = (factor: number) => (factor >= 1 ? 'Vitesse normale' : `Ralenti x${factor}`)
const describeZoom = (factor: number) => (factor < 1.05 ? 'Sans zoom' : `x${factor.toFixed(2)}`)
</script>

<template>
  <SliderField
    label="Ralenti"
    :model-value="props.effect.speed_factor"
    :min="0.25"
    :max="1"
    :step="0.05"
    :format="describeSpeed"
    @update:model-value="emit('change', { speed_factor: $event })"
  />
  <ChoiceField label="Filtre" :model-value="props.effect.color_filter" :options="COLOR_FILTER_LABELS" @update:model-value="emit('change', { color_filter: $event })" />
  <SliderField
    label="Zoom progressif"
    :model-value="props.effect.zoom_factor"
    :min="1"
    :max="2.5"
    :step="0.05"
    :format="describeZoom"
    @update:model-value="emit('change', { zoom_factor: $event })"
  />
  <ChoiceField
    v-if="props.effect.zoom_factor >= 1.05"
    label="Zoom sur"
    :model-value="props.effect.target"
    :options="ZOOM_TARGET_LABELS"
    @update:model-value="emit('change', { target: $event })"
  />
  <p class="muted small">Le passage est ralenti, en noir et blanc (ou le filtre choisi), avec un zoom lent : la vidéo s'allonge.</p>
</template>

<style scoped>
.small {
  font-size: 0.8rem;
}
</style>
