<script setup lang="ts">
import Button from 'primevue/button'
import ColorPicker from 'primevue/colorpicker'
import Slider from 'primevue/slider'
import ToggleSwitch from 'primevue/toggleswitch'
import type { ExtraCapture } from '@/domain/types'

// Where and how big an extra capture is shown in the vertical video.
defineProps<{ capture: ExtraCapture; label: string }>()
const emit = defineEmits<{ update: [changes: Partial<ExtraCapture>]; remove: [] }>()

const percent = (fraction: number) => Math.round(fraction * 100)
const withHash = (hex: string) => (hex.startsWith('#') ? hex : `#${hex}`)
</script>

<template>
  <div class="capture">
    <div class="capture-header">
      <strong>{{ label }}</strong>
      <Button icon="pi pi-trash" severity="danger" text size="small" aria-label="Supprimer la capture" @click="emit('remove')" />
    </div>
    <div class="field">
      <label>Taille : {{ percent(capture.width) }} % de la largeur</label>
      <Slider
        :model-value="capture.width"
        :min="0.1"
        :max="1"
        :step="0.01"
        @update:model-value="emit('update', { width: $event as number })"
      />
    </div>
    <div class="field">
      <label>Gauche / droite : {{ percent(capture.center_x) }} %</label>
      <Slider
        :model-value="capture.center_x"
        :min="0"
        :max="1"
        :step="0.01"
        @update:model-value="emit('update', { center_x: $event as number })"
      />
    </div>
    <div class="field">
      <label>Hauteur : {{ percent(capture.center_y) }} %</label>
      <Slider
        :model-value="capture.center_y"
        :min="0"
        :max="1"
        :step="0.01"
        @update:model-value="emit('update', { center_y: $event as number })"
      />
    </div>
    <div class="field-row">
      <label>Bordure</label>
      <span class="border-controls">
        <ColorPicker
          v-if="capture.show_border"
          :model-value="capture.border_color.slice(1)"
          @update:model-value="emit('update', { border_color: withHash($event as string) })"
        />
        <ToggleSwitch
          :model-value="capture.show_border"
          aria-label="Bordure autour de la capture"
          @update:model-value="emit('update', { show_border: $event })"
        />
      </span>
    </div>
  </div>
</template>

<style scoped>
.capture {
  border: 1px solid var(--border-subtle);
  border-left: 3px solid #ff9f1c;
  border-radius: 8px;
  padding: 0.5rem 0.75rem;
  margin-bottom: 0.75rem;
}

.capture-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
}

.border-controls {
  display: flex;
  align-items: center;
  gap: 0.5rem;
}
</style>
