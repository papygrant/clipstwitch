<script setup lang="ts">
import { computed } from 'vue'
import Button from 'primevue/button'
import InputNumber from 'primevue/inputnumber'
import { formatTime } from '@/domain/formatTime'
import { withTrimEnd, withTrimStart } from '@/domain/trim'
import { useEditorStore } from '@/stores/editorStore'
import { usePlayerStore } from '@/stores/playerStore'

// Start and end of the exported part, to the tenth of a second.
const editor = useEditorStore()
const player = usePlayerStore()
const duration = computed(() => editor.project!.source.duration_seconds)

function setStart(seconds: number | null): void {
  if (seconds === null) return
  editor.setTrim(withTrimStart(editor.project!.trim, seconds, duration.value))
}

function setEnd(seconds: number | null): void {
  if (seconds === null) return
  editor.setTrim(withTrimEnd(editor.project!.trim, seconds, duration.value))
}
</script>

<template>
  <div v-if="editor.project" class="trim-fields">
    <div class="trim-row">
      <label for="trim-start">Début</label>
      <InputNumber
        input-id="trim-start"
        :model-value="editor.trim.start"
        :min="0"
        :max="duration"
        :step="0.1"
        :min-fraction-digits="1"
        :max-fraction-digits="1"
        suffix=" s"
        show-buttons
        size="small"
        @update:model-value="setStart"
      />
      <Button
        icon="pi pi-step-backward-alt"
        severity="secondary"
        size="small"
        v-tooltip.top="'Le clip commence au curseur'"
        aria-label="Début au curseur"
        @click="setStart(player.currentTime)"
      />
    </div>
    <div class="trim-row">
      <label for="trim-end">Fin</label>
      <InputNumber
        input-id="trim-end"
        :model-value="editor.trim.end"
        :min="0"
        :max="duration"
        :step="0.1"
        :min-fraction-digits="1"
        :max-fraction-digits="1"
        suffix=" s"
        show-buttons
        size="small"
        @update:model-value="setEnd"
      />
      <Button
        icon="pi pi-step-forward-alt"
        severity="secondary"
        size="small"
        v-tooltip.top="'Le clip finit au curseur'"
        aria-label="Fin au curseur"
        @click="setEnd(player.currentTime)"
      />
    </div>
    <p class="muted small">
      Vidéo exportée : {{ formatTime(editor.trim.end - editor.trim.start) }} sur {{ formatTime(duration) }}. Tu peux
      aussi tirer les poignées blanches de la timeline.
    </p>
  </div>
</template>

<style scoped>
.trim-row {
  display: grid;
  grid-template-columns: 3rem minmax(0, 1fr) auto;
  align-items: center;
  gap: 0.5rem;
  margin-bottom: 0.5rem;
}

.trim-row :deep(.p-inputnumber) {
  width: 100%;
}

.trim-row :deep(input) {
  width: 100%;
  font-variant-numeric: tabular-nums;
}

.small {
  font-size: 0.8rem;
  margin: 0.25rem 0 0;
}
</style>
