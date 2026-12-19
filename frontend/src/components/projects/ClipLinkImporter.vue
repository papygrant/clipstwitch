<script setup lang="ts">
import { ref } from 'vue'
import Button from 'primevue/button'
import InputGroup from 'primevue/inputgroup'
import InputText from 'primevue/inputtext'
import Message from 'primevue/message'
import ProgressBar from 'primevue/progressbar'
import { projectsApi } from '@/api/projectsApi'
import { useJobRunner } from '@/composables/useJobRunner'

const emit = defineEmits<{ imported: [projectId: string] }>()

const clipUrl = ref('')
const download = useJobRunner((job) => {
  const projectId = job.result?.project_id
  if (typeof projectId === 'string') emit('imported', projectId)
})

function startImport(): void {
  const url = clipUrl.value.trim()
  if (url) void download.run(() => projectsApi.importFromUrl(url))
}
</script>

<template>
  <form class="link-importer" @submit.prevent="startImport">
    <label for="clip-url">Ou colle le lien d'un clip Twitch</label>
    <InputGroup>
      <InputText
        id="clip-url"
        v-model="clipUrl"
        placeholder="https://www.twitch.tv/papy_grant/clip/…"
        :disabled="download.isRunning.value"
      />
      <Button type="submit" label="Importer" icon="pi pi-link" :loading="download.isRunning.value" :disabled="!clipUrl.trim()" />
    </InputGroup>
    <div v-if="download.isRunning.value">
      <ProgressBar :value="download.progressPercent.value" />
      <small class="muted">{{ download.job.value?.message }}</small>
    </div>
    <Message v-if="download.failure.value" severity="error" size="small">{{ download.failure.value }}</Message>
  </form>
</template>

<style scoped>
.link-importer {
  display: flex;
  flex-direction: column;
  gap: 0.5rem;
  margin-top: 1rem;
}
</style>
