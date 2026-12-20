<script setup lang="ts">
import { computed } from 'vue'
import { FADE_MODE_LABELS } from '@/domain/effects'
import type { FadeEffect, FadeMode } from '@/domain/types'
import ChoiceField from '../fields/ChoiceField.vue'
import ColorField from '../fields/ColorField.vue'
import PresetButtons from '../fields/PresetButtons.vue'

const props = defineProps<{ effect: FadeEffect }>()
const emit = defineEmits<{ change: [changes: Partial<FadeEffect>] }>()

const BLACK = '#000000'
const WHITE = '#FFFFFF'
const PRESETS = [
  { label: 'Ouverture au noir', mode: 'fade_in', color: BLACK },
  { label: 'Fondu au noir', mode: 'fade_out', color: BLACK },
  { label: 'Passage au noir', mode: 'dip', color: BLACK },
  { label: 'Passage au blanc', mode: 'dip', color: WHITE },
  { label: 'Fondu au blanc', mode: 'fade_out', color: WHITE },
] as const

const MODE_HINTS: Record<FadeMode, string> = {
  fade_in: "L'image sort de la couleur : idéal au tout début de la vidéo.",
  dip: "L'image passe à la couleur au milieu de l'effet, puis revient : idéal entre deux scènes.",
  fade_out: "L'image disparaît dans la couleur : idéal à la toute fin de la vidéo.",
}
const hint = computed(() => MODE_HINTS[props.effect.mode])
</script>

<template>
  <PresetButtons
    :presets="PRESETS"
    :is-selected="(preset) => preset.mode === props.effect.mode && preset.color === props.effect.color.toUpperCase()"
    @pick="emit('change', { mode: $event.mode, color: $event.color })"
  />
  <ChoiceField label="Type de fondu" :model-value="props.effect.mode" :options="FADE_MODE_LABELS" @update:model-value="emit('change', { mode: $event })" />
  <ColorField label="Couleur du fondu" :model-value="props.effect.color" @update:model-value="emit('change', { color: $event })" />
  <p class="muted small">{{ hint }}</p>
</template>

<style scoped>
.small {
  font-size: 0.8rem;
}
</style>
