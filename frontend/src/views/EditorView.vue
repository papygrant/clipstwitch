<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import Button from 'primevue/button'
import Dialog from 'primevue/dialog'
import InputText from 'primevue/inputtext'
import Message from 'primevue/message'
import ProgressBar from 'primevue/progressbar'
import Tabs from 'primevue/tabs'
import TabList from 'primevue/tablist'
import Tab from 'primevue/tab'
import TabPanels from 'primevue/tabpanels'
import TabPanel from 'primevue/tabpanel'
import { projectsApi } from '@/api/projectsApi'
import { useJobRunner } from '@/composables/useJobRunner'
import { useTrimmedPlayback } from '@/composables/useTrimmedPlayback'
import { useEditorStore } from '@/stores/editorStore'
import { usePlayerStore } from '@/stores/playerStore'
import SourceStage from '@/components/editor/SourceStage.vue'
import PlaybackControls from '@/components/editor/PlaybackControls.vue'
import SceneTimeline from '@/components/editor/SceneTimeline.vue'
import VerticalPreview from '@/components/editor/VerticalPreview.vue'
import ScenePanel from '@/components/editor/ScenePanel.vue'
import BrandingPanel from '@/components/editor/BrandingPanel.vue'
import FramePanel from '@/components/editor/FramePanel.vue'
import TextCardsPanel from '@/components/editor/TextCardsPanel.vue'
import AudioPanel from '@/components/editor/AudioPanel.vue'
import ExportPanel from '@/components/editor/ExportPanel.vue'
import TemplatePanel from '@/components/editor/TemplatePanel.vue'
import EffectsPanel from '@/components/editor/effects/EffectsPanel.vue'

const props = defineProps<{ projectId: string }>()
const route = useRoute()
const router = useRouter()
const editor = useEditorStore()
const player = usePlayerStore()
const loadError = ref<string | null>(null)
const analysis = useJobRunner(() => editor.reload())
// The export runs here, not in its dialog, so closing the dialog never loses its progress.
const render = useJobRunner(() => editor.reload())
const isTemplatesDialogOpen = ref(false)
const isExportDialogOpen = ref(false)
const exportButtonLabel = computed(() =>
  render.isRunning.value ? `Export ${render.progressPercent.value} %` : 'Export',
)

// The save state is a single icon; its meaning is in the tooltip.
const SAVE_STATE_ICONS = {
  saved: { icon: 'pi pi-check', label: 'Enregistré' },
  pending: { icon: 'pi pi-circle-fill', label: 'Modifications en attente' },
  saving: { icon: 'pi pi-spin pi-spinner', label: 'Enregistrement…' },
  error: { icon: 'pi pi-exclamation-triangle', label: 'Erreur d’enregistrement' },
} as const
const saveIndicator = computed(() => SAVE_STATE_ICONS[editor.saveState])

function startAnalysis(): void {
  void analysis.run(() => projectsApi.startAnalysis(props.projectId))
}

useTrimmedPlayback()

function handleShortcut(event: KeyboardEvent): void {
  const target = event.target as HTMLElement
  if (['INPUT', 'TEXTAREA'].includes(target.tagName) || target.isContentEditable) return
  const withControl = event.ctrlKey || event.metaKey
  if (withControl && event.key.toLowerCase() === 'z') {
    event.preventDefault()
    if (event.shiftKey) editor.redo()
    else editor.undo()
  } else if (withControl && event.key.toLowerCase() === 'y') {
    event.preventDefault()
    editor.redo()
  } else if (withControl) {
    return
  } else if (event.code === 'Space') {
    event.preventDefault()
    player.togglePlayback()
  } else if (event.key.toLowerCase() === 's') {
    editor.splitAt(player.currentTime)
  }
}

onMounted(async () => {
  try {
    await editor.load(props.projectId)
  } catch (error) {
    loadError.value = error instanceof Error ? error.message : String(error)
    return
  }
  // A freshly imported video is analysed right away.
  if (route.query.analyse) {
    await router.replace({ query: {} })
    startAnalysis()
  }
  window.addEventListener('keydown', handleShortcut)
})

onBeforeUnmount(() => {
  window.removeEventListener('keydown', handleShortcut)
  void editor.flushSave()
})
</script>

<template>
  <Message v-if="loadError" severity="error">{{ loadError }}</Message>
  <section v-else-if="editor.project" class="editor">
    <Dialog v-model:visible="isTemplatesDialogOpen" header="Modèles" modal :style="{ width: '30rem' }">
      <TemplatePanel />
    </Dialog>
    <Dialog v-model:visible="isExportDialogOpen" header="Export" modal :style="{ width: '30rem' }">
      <ExportPanel :render="render" />
    </Dialog>

    <header class="editor-header">
      <Button icon="pi pi-arrow-left" text aria-label="Retour" @click="router.push({ name: 'projects' })" />
      <InputText
        class="project-name"
        :model-value="editor.project.name"
        @update:model-value="editor.rename($event ?? '')"
      />
      <i
        :class="[saveIndicator.icon, 'save-indicator', `save-indicator--${editor.saveState}`]"
        :aria-label="saveIndicator.label"
        v-tooltip.bottom="editor.saveError ?? saveIndicator.label"
      />
      <Button
        icon="pi pi-undo"
        text
        severity="secondary"
        aria-label="Annuler"
        v-tooltip.bottom="'Annuler (Ctrl+Z)'"
        :disabled="!editor.canUndo"
        @click="editor.undo()"
      />
      <Button
        icon="pi pi-undo"
        class="redo-button"
        text
        severity="secondary"
        aria-label="Rétablir"
        v-tooltip.bottom="'Rétablir (Ctrl+Y)'"
        :disabled="!editor.canRedo"
        @click="editor.redo()"
      />
      <span class="spacer" />
      <Button label="Modèles" icon="pi pi-bookmark" severity="secondary" @click="isTemplatesDialogOpen = true" />
      <Button
        :label="exportButtonLabel"
        icon="pi pi-download"
        :loading="render.isRunning.value"
        @click="isExportDialogOpen = true"
      />
      <Button
        label="Dossiers import/export"
        icon="pi pi-folder-open"
        text
        @click="router.push({ name: 'settings' })"
      />
    </header>

    <div v-if="analysis.isRunning.value" class="analysis-progress">
      <ProgressBar :value="analysis.progressPercent.value" />
      <small class="muted">{{ analysis.job.value?.message }}</small>
    </div>
    <Message v-if="analysis.failure.value" severity="error">{{ analysis.failure.value }}</Message>

    <div class="editor-grid">
      <div class="source-column panel">
        <SourceStage :video-url="projectsApi.sourceUrl(editor.project.id)" />
        <PlaybackControls />
        <SceneTimeline />
        <p class="muted shortcuts">Raccourcis : Espace = lecture/pause · S = couper la scène · Ctrl+Z / Ctrl+Y = annuler / rétablir · flèches = déplacer le cadre sélectionné (Maj = plus vite)</p>
      </div>

      <div class="preview-column">
        <VerticalPreview />
      </div>

      <div class="settings-column panel">
        <Tabs value="scene" scrollable>
          <TabList>
            <Tab value="scene">Scène</Tab>
            <Tab value="texts">Textes</Tab>
            <Tab value="effects">Effets</Tab>
            <Tab value="audio">Son</Tab>
            <Tab value="branding">Habillage</Tab>
          </TabList>
          <TabPanels>
            <TabPanel value="scene"><ScenePanel :is-detecting="analysis.isRunning.value" @detect="startAnalysis" /></TabPanel>
            <TabPanel value="texts"><TextCardsPanel /></TabPanel>
            <TabPanel value="effects"><EffectsPanel /></TabPanel>
            <TabPanel value="audio"><AudioPanel /></TabPanel>
            <TabPanel value="branding">
              <h3 class="section-title">Bandeau de la chaîne</h3>
              <BrandingPanel />
              <h3 class="section-title">Cadre</h3>
              <FramePanel />
            </TabPanel>
          </TabPanels>
        </Tabs>
      </div>
    </div>
  </section>
</template>

<style scoped>
/* The editor fills the window exactly: only the settings column scrolls. */
.editor {
  height: 100%;
  display: flex;
  flex-direction: column;
}

.editor-header {
  display: flex;
  align-items: center;
  gap: 0.75rem;
  margin-bottom: 0.75rem;
}

.project-name {
  font-size: 1.1rem;
  font-weight: 800;
  min-width: 18rem;
}

.save-indicator {
  font-size: 1rem;
  color: var(--text-muted);
}

.save-indicator--saved {
  color: #00c8af;
}

.save-indicator--pending {
  font-size: 0.5rem;
}

.save-indicator--error {
  color: #ff4f4f;
}

.spacer {
  flex: 1;
}

.analysis-progress {
  margin-bottom: 0.75rem;
}

.editor-grid {
  flex: 1;
  min-height: 0;
  display: grid;
  grid-template-columns: minmax(0, 1fr) 320px 380px;
  gap: 1rem;
}

.source-column,
.preview-column {
  min-height: 0;
  display: flex;
  flex-direction: column;
}

.redo-button :deep(.pi) {
  transform: scaleX(-1);
}

/* Five tabs fit in the column, and stay visible while the settings scroll. */
.settings-column :deep(.p-tablist) {
  position: sticky;
  top: 0;
  z-index: 3;
}

.settings-column :deep(.p-tab) {
  padding: 0.75rem 0.65rem;
  font-size: 0.85rem;
}

.settings-column {
  min-height: 0;
  padding: 0.25rem;
  overflow-y: auto;
}

.section-title {
  margin: 0.5rem 0 0.9rem;
}

.section-title:not(:first-child) {
  margin-top: 1.5rem;
}

.shortcuts {
  font-size: 0.8rem;
  margin: 0.5rem 0 0;
}

/* Narrow windows: the settings go below and the page scrolls. */
@media (max-width: 1300px) {
  .editor {
    height: auto;
  }

  .editor-grid {
    grid-template-columns: minmax(0, 1fr) 280px;
  }

  .source-column,
  .preview-column {
    height: 60vh;
  }

  .settings-column {
    grid-column: 1 / -1;
  }
}
</style>
