<script setup lang="ts">
import { computed } from 'vue'
import Button from 'primevue/button'
import ProgressBar from 'primevue/progressbar'
import Message from 'primevue/message'
import { projectsApi } from '@/api/projectsApi'
import type { useJobRunner } from '@/composables/useJobRunner'
import { useEditorStore } from '@/stores/editorStore'

// The export job is owned by the editor page, so it keeps running when this panel is closed.
const props = defineProps<{ render: ReturnType<typeof useJobRunner> }>()
const editor = useEditorStore()
const render = props.render
const exports = computed(() => editor.project?.exports ?? [])

async function startRender(): Promise<void> {
  await editor.flushSave()
  await render.run(() => projectsApi.startRender(editor.project!.id))
}
</script>

<template>
  <div v-if="editor.project">
    <p class="muted">Vidéo 1080×1920 (H.264 + AAC), prête pour TikTok, Reels et Shorts.</p>
    <Button
      label="Exporter la vidéo verticale"
      icon="pi pi-download"
      class="full-width"
      :loading="render.isRunning.value"
      @click="startRender"
    />
    <div v-if="render.isRunning.value" class="job-progress">
      <ProgressBar :value="render.progressPercent.value" />
      <small class="muted">{{ render.job.value?.message }}</small>
    </div>
    <Message v-if="render.failure.value" severity="error" size="small">{{ render.failure.value }}</Message>
    <p class="muted small">
      Le dossier d'enregistrement se règle dans
      <RouterLink :to="{ name: 'settings' }">Dossiers import/export</RouterLink>.
    </p>

    <template v-if="exports.length">
      <h4>Exports</h4>
      <video class="last-render" :src="projectsApi.exportUrl(editor.project.id, exports[0]!.id)" controls />
      <ul class="export-list">
        <li v-for="exported in exports" :key="exported.id">
          <i class="pi pi-file-export" />
          <span class="export-path">{{ exported.path }}</span>
          <small class="muted">{{ new Date(exported.created_at).toLocaleString('fr-FR') }}</small>
        </li>
      </ul>
    </template>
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

.small a {
  color: #bf94ff;
}

.last-render {
  width: 100%;
  max-height: 420px;
  background: #000;
  border-radius: 8px;
}

.export-list {
  list-style: none;
  padding: 0;
  font-size: 0.85rem;
  display: flex;
  flex-direction: column;
  gap: 0.5rem;
}

.export-list li {
  display: grid;
  grid-template-columns: auto 1fr;
  column-gap: 0.4rem;
}

.export-list small {
  grid-column: 2;
}

.export-path {
  word-break: break-all;
  user-select: all;
}
</style>
