<script setup lang="ts">
import Button from 'primevue/button'
import ColorPicker from 'primevue/colorpicker'
import Slider from 'primevue/slider'
import Textarea from 'primevue/textarea'
import ToggleSwitch from 'primevue/toggleswitch'
import type { TextCard } from '@/domain/types'

// The settings shared by every text card (the intro, the end screen).
defineProps<{ card: TextCard; idPrefix: string }>()
const emit = defineEmits<{ update: [changes: Partial<TextCard>] }>()

const POSITION_PRESETS = [
  { label: 'En haut', center_y: 0.18 },
  { label: 'Au milieu', center_y: 0.5 },
  { label: 'En bas', center_y: 0.72 },
]

/** ColorPicker works with hex without "#"; the project stores "#RRGGBB". */
const withHash = (hex: string) => (hex.startsWith('#') ? hex : `#${hex}`)
const percent = (fraction: number) => Math.round(fraction * 100)
</script>

<template>
  <div>
    <div class="field">
      <label :for="`${idPrefix}-text`">Texte (Entrée pour aller à la ligne)</label>
      <Textarea
        :id="`${idPrefix}-text`"
        :model-value="card.text"
        rows="2"
        auto-resize
        @update:model-value="emit('update', { text: $event ?? '' })"
      />
    </div>

    <div class="field">
      <label>Durée : {{ card.duration_seconds.toFixed(1) }} s</label>
      <Slider
        :model-value="card.duration_seconds"
        :min="0.5"
        :max="10"
        :step="0.5"
        @update:model-value="emit('update', { duration_seconds: $event as number })"
      />
    </div>

    <h4>Position</h4>
    <div class="presets">
      <Button
        v-for="preset in POSITION_PRESETS"
        :key="preset.label"
        :label="preset.label"
        size="small"
        severity="secondary"
        @click="emit('update', { center_x: 0.5, center_y: preset.center_y })"
      />
    </div>
    <div class="field">
      <label>Hauteur : {{ percent(card.center_y) }} %</label>
      <Slider
        :model-value="card.center_y"
        :min="0"
        :max="1"
        :step="0.01"
        @update:model-value="emit('update', { center_y: $event as number })"
      />
    </div>
    <div class="field">
      <label>Gauche / droite : {{ percent(card.center_x) }} %</label>
      <Slider
        :model-value="card.center_x"
        :min="0"
        :max="1"
        :step="0.01"
        @update:model-value="emit('update', { center_x: $event as number })"
      />
    </div>

    <h4>Style</h4>
    <div class="field">
      <label>Taille : {{ card.font_size }} px</label>
      <Slider
        :model-value="card.font_size"
        :min="30"
        :max="200"
        @update:model-value="emit('update', { font_size: $event as number })"
      />
    </div>
    <div class="field-row">
      <label>Couleur du texte</label>
      <ColorPicker
        :model-value="card.text_color.slice(1)"
        @update:model-value="emit('update', { text_color: withHash($event as string) })"
      />
    </div>
    <div class="field-row">
      <label>Fond derrière le texte</label>
      <ToggleSwitch
        :model-value="card.show_background"
        @update:model-value="emit('update', { show_background: $event })"
      />
    </div>
    <template v-if="card.show_background">
      <div class="field-row">
        <label>Couleur du fond</label>
        <ColorPicker
          :model-value="card.background_color.slice(1)"
          @update:model-value="emit('update', { background_color: withHash($event as string) })"
        />
      </div>
      <div class="field">
        <label>Opacité du fond : {{ percent(card.background_opacity) }} %</label>
        <Slider
          :model-value="card.background_opacity"
          :min="0"
          :max="1"
          :step="0.05"
          @update:model-value="emit('update', { background_opacity: $event as number })"
        />
      </div>
    </template>

  </div>
</template>

<style scoped>
h4 {
  margin: 1.2rem 0 0.6rem;
}

.presets {
  display: flex;
  gap: 0.4rem;
  margin-bottom: 0.9rem;
}
</style>
