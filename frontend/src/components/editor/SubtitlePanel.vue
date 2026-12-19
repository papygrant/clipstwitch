<script setup lang="ts">
import { computed } from 'vue'
import Button from 'primevue/button'
import InputNumber from 'primevue/inputnumber'
import InputText from 'primevue/inputtext'
import ProgressBar from 'primevue/progressbar'
import Slider from 'primevue/slider'
import ToggleSwitch from 'primevue/toggleswitch'
import ColorPicker from 'primevue/colorpicker'
import Message from 'primevue/message'
import { projectsApi } from '@/api/projectsApi'
import type { SubtitleCue } from '@/domain/types'
import { useJobRunner } from '@/composables/useJobRunner'
import { useEditorStore } from '@/stores/editorStore'
import { usePlayerStore } from '@/stores/playerStore'

const editor = useEditorStore()
const player = usePlayerStore()
const transcription = useJobRunner(() => editor.reload())

const style = computed(() => editor.project!.subtitle_style)
const cues = computed(() => editor.project?.subtitles ?? [])
const DEFAULT_CUE_SECONDS = 1.5

function isActive(cue: SubtitleCue): boolean {
  return player.currentTime >= cue.start_seconds && player.currentTime < cue.end_seconds
}

function updateCue(cueId: string, changes: Partial<SubtitleCue>): void {
  editor.setSubtitles(cues.value.map((cue) => (cue.id === cueId ? { ...cue, ...changes } : cue)))
}

function removeCue(cueId: string): void {
  editor.setSubtitles(cues.value.filter((cue) => cue.id !== cueId))
}

function addCueAtPlayhead(): void {
  const start = player.currentTime
  const end = Math.min(start + DEFAULT_CUE_SECONDS, editor.project?.source.duration_seconds ?? start + DEFAULT_CUE_SECONDS)
  editor.setSubtitles([
    ...cues.value,
    { id: crypto.randomUUID().replaceAll('-', '').slice(0, 12), start_seconds: start, end_seconds: end, text: 'Nouveau texte' },
  ])
}

function generate(): void {
  void transcription.run(() => projectsApi.startTranscription(editor.project!.id))
}

/** ColorPicker works with hex without "#"; the project stores "#RRGGBB". */
const withHash = (hex: string) => (hex.startsWith('#') ? hex : `#${hex}`)
</script>

<template>
  <div v-if="editor.project">
    <div class="field-row">
      <label>Afficher les sous-titres</label>
      <ToggleSwitch :model-value="style.enabled" @update:model-value="editor.updateSubtitleStyle({ enabled: $event })" />
    </div>

    <Button
      :label="cues.length ? 'Regénérer avec Whisper' : 'Générer avec Whisper'"
      icon="pi pi-microphone"
      :loading="transcription.isRunning.value"
      class="full-width"
      @click="generate"
    />
    <div v-if="transcription.isRunning.value" class="job-progress">
      <ProgressBar :value="transcription.progressPercent.value" />
      <small class="muted">{{ transcription.job.value?.message }}</small>
    </div>
    <Message v-if="transcription.failure.value" severity="error" size="small">{{ transcription.failure.value }}</Message>
    <p v-if="cues.length" class="muted small">Regénérer remplace les sous-titres actuels.</p>

    <h4>Style</h4>
    <div class="field">
      <label>Taille : {{ style.font_size }} px</label>
      <Slider :model-value="style.font_size" :min="40" :max="140" @update:model-value="editor.updateSubtitleStyle({ font_size: $event as number })" />
    </div>
    <div class="field">
      <label>Position verticale : {{ style.vertical_offset > 0 ? '+' : '' }}{{ style.vertical_offset }} px</label>
      <Slider :model-value="style.vertical_offset" :min="-500" :max="150" @update:model-value="editor.updateSubtitleStyle({ vertical_offset: $event as number })" />
    </div>
    <div class="field-row">
      <label>Majuscules</label>
      <ToggleSwitch :model-value="style.uppercase" @update:model-value="editor.updateSubtitleStyle({ uppercase: $event })" />
    </div>
    <div class="field-row">
      <label>Couleur du texte / du contour</label>
      <span class="colors">
        <ColorPicker :model-value="style.text_color.slice(1)" @update:model-value="editor.updateSubtitleStyle({ text_color: withHash($event as string) })" />
        <ColorPicker :model-value="style.outline_color.slice(1)" @update:model-value="editor.updateSubtitleStyle({ outline_color: withHash($event as string) })" />
      </span>
    </div>

    <div class="cues-header">
      <h4>Textes ({{ cues.length }})</h4>
      <Button label="Ajouter" icon="pi pi-plus" size="small" text @click="addCueAtPlayhead" />
    </div>
    <ul class="cue-list">
      <li v-for="cue in cues" :key="cue.id" :class="{ active: isActive(cue) }">
        <div class="cue-times">
          <InputNumber
            :model-value="cue.start_seconds"
            :min-fraction-digits="2"
            :max-fraction-digits="2"
            :step="0.1"
            suffix=" s"
            size="small"
            @update:model-value="updateCue(cue.id, { start_seconds: $event ?? 0 })"
          />
          <InputNumber
            :model-value="cue.end_seconds"
            :min-fraction-digits="2"
            :max-fraction-digits="2"
            :step="0.1"
            suffix=" s"
            size="small"
            @update:model-value="updateCue(cue.id, { end_seconds: $event ?? cue.start_seconds + 0.5 })"
          />
          <Button icon="pi pi-play" text size="small" v-tooltip.top="'Aller à ce texte'" @click="player.seek(cue.start_seconds)" />
          <Button icon="pi pi-times" text severity="danger" size="small" v-tooltip.top="'Supprimer'" @click="removeCue(cue.id)" />
        </div>
        <InputText :model-value="cue.text" size="small" fluid @update:model-value="updateCue(cue.id, { text: $event ?? '' })" />
      </li>
    </ul>
  </div>
</template>

<style scoped>
.full-width {
  width: 100%;
}

.job-progress {
  margin-top: 0.5rem;
}

.small {
  font-size: 0.8rem;
}

h4 {
  margin: 1.2rem 0 0.6rem;
}

.colors {
  display: flex;
  gap: 0.5rem;
}

.cues-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
}

.cue-list {
  list-style: none;
  margin: 0;
  padding: 0;
  display: flex;
  flex-direction: column;
  gap: 0.5rem;
}

.cue-list li {
  padding: 0.5rem;
  border-radius: 8px;
  background: var(--surface-raised);
  border: 1px solid transparent;
}

.cue-list li.active {
  border-color: #00c8af;
}

.cue-times {
  display: flex;
  align-items: center;
  gap: 0.25rem;
  margin-bottom: 0.35rem;
}

.cue-times :deep(input) {
  width: 5.5rem;
}
</style>
