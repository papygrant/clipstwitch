<script setup lang="ts">
import { computed } from 'vue'
import Button from 'primevue/button'
import SelectButton from 'primevue/selectbutton'
import Message from 'primevue/message'
import { formatTime } from '@/domain/formatTime'
import type { SceneLayout } from '@/domain/types'
import { useEditorStore } from '@/stores/editorStore'
import { usePlayerStore } from '@/stores/playerStore'
import ClipTrimFields from './ClipTrimFields.vue'
import ExtraCaptureFields from './ExtraCaptureFields.vue'

// The detection job belongs to the editor page, which also starts it right after an import.
defineProps<{ isDetecting: boolean }>()
const emit = defineEmits<{ detect: [] }>()
const editor = useEditorStore()
const player = usePlayerStore()

const LAYOUT_OPTIONS: { label: string; value: SceneLayout }[] = [
  { label: 'Cam + jeu', value: 'split' },
  { label: 'Plein cadre', value: 'single' },
]

const scene = computed(() => editor.sceneAt(player.currentTime))
const sceneNumber = computed(() => (editor.project && scene.value ? editor.project.scenes.indexOf(scene.value) + 1 : 0))
</script>

<template>
  <div v-if="scene && editor.project">
    <Button
      label="Détecter la cam automatiquement"
      icon="pi pi-sparkles"
      severity="secondary"
      class="detect-button"
      :loading="isDetecting"
      v-tooltip.bottom="'Remplace les scènes actuelles par une nouvelle détection'"
      @click="emit('detect')"
    />

    <h3>Début et fin du clip</h3>
    <ClipTrimFields />

    <h3 class="section-gap">Scène {{ sceneNumber }} / {{ editor.project.scenes.length }}</h3>
    <p class="muted">{{ formatTime(scene.start_seconds) }} → {{ formatTime(scene.end_seconds) }}</p>

    <div class="field">
      <label>Mise en page de la scène</label>
      <SelectButton
        :model-value="scene.layout"
        :options="LAYOUT_OPTIONS"
        option-label="label"
        option-value="value"
        :allow-empty="false"
        @update:model-value="editor.setSceneLayout(scene.id, $event)"
      />
    </div>

    <Message severity="secondary" size="small" class="hint">
      Déplace les cadres sur la vidéo source, et tire un coin ou un côté pour les redimensionner. Si un cadre ne remplit pas sa
      zone, le reste est noir : fais-le glisser sur l'aperçu vertical pour le placer. Quand la cam change de place,
      mets la vidéo à cet instant et clique « Couper la scène ici ».
    </Message>

    <div class="actions">
      <Button label="Couper ici" icon="pi pi-th-large" severity="secondary" @click="editor.splitAt(player.currentTime)" />
      <Button
        label="Supprimer la scène"
        icon="pi pi-trash"
        severity="danger"
        outlined
        :disabled="editor.project.scenes.length <= 1"
        @click="editor.deleteScene(scene.id)"
      />
    </div>

    <h3 class="section-gap">Captures en plus</h3>
    <p class="muted small">
      Montre un autre endroit de l'image (score, chat, détail du jeu) où tu veux. Règle la zone avec le cadre orange
      sur la vidéo source.
    </p>
    <ExtraCaptureFields
      v-for="(capture, index) in scene.extra_captures"
      :key="capture.id"
      :capture="capture"
      :label="`Capture ${index + 1}`"
      @update="editor.updateExtraCapture(scene.id, capture.id, $event)"
      @remove="editor.removeExtraCapture(scene.id, capture.id)"
    />
    <Button
      label="Ajouter une capture"
      icon="pi pi-plus"
      severity="secondary"
      size="small"
      @click="editor.addExtraCapture(scene.id)"
    />
  </div>
</template>

<style scoped>
.detect-button {
  width: 100%;
  margin-bottom: 1rem;
}

h3 {
  margin: 0 0 0.2rem;
}

.section-gap {
  margin-top: 1.5rem;
  padding-top: 1rem;
  border-top: 1px solid var(--border-subtle);
}

.small {
  font-size: 0.8rem;
}

.hint {
  margin-bottom: 1rem;
}

.actions {
  display: flex;
  flex-wrap: wrap;
  gap: 0.5rem;
}
</style>
