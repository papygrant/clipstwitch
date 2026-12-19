<script setup lang="ts">
import { computed } from 'vue'
import Button from 'primevue/button'
import ColorPicker from 'primevue/colorpicker'
import Slider from 'primevue/slider'
import Textarea from 'primevue/textarea'
import ToggleSwitch from 'primevue/toggleswitch'
import { useEditorStore } from '@/stores/editorStore'
import { usePlayerStore } from '@/stores/playerStore'

const editor = useEditorStore()
const player = usePlayerStore()
const intro = computed(() => editor.project!.intro_text)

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
  <div v-if="editor.project">
    <div class="field-row">
      <label>Texte d'intro</label>
      <ToggleSwitch :model-value="intro.enabled" @update:model-value="editor.updateIntroText({ enabled: $event })" />
    </div>
    <p class="muted small">Un titre affiché au début de la vidéo, qui s'efface au bout de quelques secondes.</p>

    <div :class="{ disabled: !intro.enabled }">
      <div class="field">
        <label for="intro-text">Texte (Entrée pour aller à la ligne)</label>
        <Textarea
          id="intro-text"
          :model-value="intro.text"
          rows="2"
          auto-resize
          @update:model-value="editor.updateIntroText({ text: $event ?? '' })"
        />
      </div>

      <div class="field">
        <label>Durée : {{ intro.duration_seconds.toFixed(1) }} s</label>
        <Slider
          :model-value="intro.duration_seconds"
          :min="0.5"
          :max="10"
          :step="0.5"
          @update:model-value="editor.updateIntroText({ duration_seconds: $event as number })"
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
          @click="editor.updateIntroText({ center_x: 0.5, center_y: preset.center_y })"
        />
      </div>
      <div class="field">
        <label>Hauteur : {{ percent(intro.center_y) }} %</label>
        <Slider
          :model-value="intro.center_y"
          :min="0"
          :max="1"
          :step="0.01"
          @update:model-value="editor.updateIntroText({ center_y: $event as number })"
        />
      </div>
      <div class="field">
        <label>Gauche / droite : {{ percent(intro.center_x) }} %</label>
        <Slider
          :model-value="intro.center_x"
          :min="0"
          :max="1"
          :step="0.01"
          @update:model-value="editor.updateIntroText({ center_x: $event as number })"
        />
      </div>

      <h4>Style</h4>
      <div class="field">
        <label>Taille : {{ intro.font_size }} px</label>
        <Slider
          :model-value="intro.font_size"
          :min="30"
          :max="200"
          @update:model-value="editor.updateIntroText({ font_size: $event as number })"
        />
      </div>
      <div class="field-row">
        <label>Couleur du texte</label>
        <ColorPicker
          :model-value="intro.text_color.slice(1)"
          @update:model-value="editor.updateIntroText({ text_color: withHash($event as string) })"
        />
      </div>
      <div class="field-row">
        <label>Fond derrière le texte</label>
        <ToggleSwitch
          :model-value="intro.show_background"
          @update:model-value="editor.updateIntroText({ show_background: $event })"
        />
      </div>
      <template v-if="intro.show_background">
        <div class="field-row">
          <label>Couleur du fond</label>
          <ColorPicker
            :model-value="intro.background_color.slice(1)"
            @update:model-value="editor.updateIntroText({ background_color: withHash($event as string) })"
          />
        </div>
        <div class="field">
          <label>Opacité du fond : {{ percent(intro.background_opacity) }} %</label>
          <Slider
            :model-value="intro.background_opacity"
            :min="0"
            :max="1"
            :step="0.05"
            @update:model-value="editor.updateIntroText({ background_opacity: $event as number })"
          />
        </div>
      </template>

      <Button label="Revoir l'intro" icon="pi pi-replay" text size="small" @click="player.seek(0)" />
    </div>
  </div>
</template>

<style scoped>
.small {
  font-size: 0.8rem;
}

.disabled {
  opacity: 0.45;
}

h4 {
  margin: 1.2rem 0 0.6rem;
}

.presets {
  display: flex;
  gap: 0.4rem;
  margin-bottom: 0.9rem;
}
</style>
