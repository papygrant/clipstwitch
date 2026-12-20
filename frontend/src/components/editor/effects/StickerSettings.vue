<script setup lang="ts">
import type { StickerEffect } from '@/domain/types'
import SliderField from '../fields/SliderField.vue'
import MediaPicker from '../fields/MediaPicker.vue'
import PlacementSettings from './PlacementSettings.vue'

const props = defineProps<{ effect: StickerEffect }>()
const emit = defineEmits<{ change: [changes: Partial<StickerEffect>] }>()
</script>

<template>
  <h4>Image</h4>
  <MediaPicker kind="image" :selected-id="props.effect.media_id" @select="emit('change', { media_id: $event.id })" />
  <template v-if="props.effect.media_id">
    <SliderField
      label="Taille"
      :model-value="props.effect.width_ratio"
      :min="0.05"
      :max="1"
      :step="0.01"
      :format="(value) => `${Math.round(value * 100)} % de la largeur`"
      @update:model-value="emit('change', { width_ratio: $event })"
    />
    <PlacementSettings :effect="props.effect" @change="emit('change', $event)" />
  </template>
</template>

<style scoped>
h4 {
  margin: 0 0 0.6rem;
}
</style>
