<script setup lang="ts">
import type { MediaAsset, SoundEffect } from '@/domain/types'
import SliderField from '../fields/SliderField.vue'
import MediaPicker from '../fields/MediaPicker.vue'

const props = defineProps<{ effect: SoundEffect }>()
const emit = defineEmits<{ change: [changes: Partial<SoundEffect>] }>()

/** Picking a sound also sets the effect's duration to the sound's length. */
function select(asset: MediaAsset): void {
  emit('change', { media_id: asset.id, duration_seconds: asset.duration_seconds ?? props.effect.duration_seconds })
}
</script>

<template>
  <h4>Son</h4>
  <MediaPicker kind="sound" :selected-id="props.effect.media_id" @select="select" />
  <SliderField
    v-if="props.effect.media_id"
    label="Volume"
    :model-value="props.effect.volume"
    :min="0"
    :max="2"
    :step="0.05"
    :format="(value) => `${Math.round(value * 100)} %`"
    @update:model-value="emit('change', { volume: $event })"
  />
</template>

<style scoped>
h4 {
  margin: 0 0 0.6rem;
}
</style>
