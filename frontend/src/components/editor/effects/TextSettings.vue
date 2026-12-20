<script setup lang="ts">
import Textarea from 'primevue/textarea'
import ToggleSwitch from 'primevue/toggleswitch'
import type { TextEffect } from '@/domain/types'
import ColorField from '../fields/ColorField.vue'
import SliderField from '../fields/SliderField.vue'
import PlacementSettings from './PlacementSettings.vue'

const props = defineProps<{ effect: TextEffect }>()
const emit = defineEmits<{ change: [changes: Partial<TextEffect>] }>()
</script>

<template>
  <div class="field">
    <label for="effect-text">Texte (Entrée pour aller à la ligne)</label>
    <Textarea
      id="effect-text"
      :model-value="props.effect.text"
      rows="2"
      auto-resize
      maxlength="200"
      @update:model-value="($event ?? '').trim() && emit('change', { text: $event })"
    />
  </div>
  <PlacementSettings :effect="props.effect" @change="emit('change', $event)" />
  <SliderField
    label="Taille"
    :model-value="props.effect.font_size"
    :min="30"
    :max="200"
    :format="(value) => `${value} px`"
    @update:model-value="emit('change', { font_size: $event })"
  />
  <ColorField label="Couleur du texte" :model-value="props.effect.text_color" @update:model-value="emit('change', { text_color: $event })" />
  <div class="field-row">
    <label>Fond derrière le texte</label>
    <ToggleSwitch :model-value="props.effect.show_background" @update:model-value="emit('change', { show_background: $event })" />
  </div>
  <template v-if="props.effect.show_background">
    <ColorField
      label="Couleur du fond"
      :model-value="props.effect.background_color"
      @update:model-value="emit('change', { background_color: $event })"
    />
    <SliderField
      label="Opacité du fond"
      :model-value="props.effect.background_opacity"
      :min="0"
      :max="1"
      :step="0.05"
      :format="(value) => `${Math.round(value * 100)} %`"
      @update:model-value="emit('change', { background_opacity: $event })"
    />
  </template>
</template>
