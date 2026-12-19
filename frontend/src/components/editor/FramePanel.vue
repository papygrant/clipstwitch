<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import Button from 'primevue/button'
import Message from 'primevue/message'
import ToggleSwitch from 'primevue/toggleswitch'
import { framesApi } from '@/api/framesApi'
import type { FramePreset } from '@/domain/types'
import { useEditorStore } from '@/stores/editorStore'

const editor = useEditorStore()
const frame = computed(() => editor.project!.frame)
const frames = ref<FramePreset[]>([])
const fileInput = ref<HTMLInputElement | null>(null)
const isUploading = ref(false)
const uploadError = ref<string | null>(null)

async function loadFrames(): Promise<void> {
  frames.value = await framesApi.list()
}

async function uploadFrame(files: FileList | null): Promise<void> {
  const file = files?.[0]
  if (!file) return
  isUploading.value = true
  uploadError.value = null
  try {
    const uploaded = await framesApi.upload(file, file.name.replace(/\.[^.]+$/, ''))
    await loadFrames()
    editor.updateFrame({ enabled: true, frame_id: uploaded.id })
  } catch (error) {
    uploadError.value = error instanceof Error ? error.message : String(error)
  } finally {
    isUploading.value = false
    if (fileInput.value) fileInput.value.value = ''
  }
}

async function removeFrame(frameId: string): Promise<void> {
  await framesApi.remove(frameId)
  await loadFrames()
  if (frame.value.frame_id === frameId) editor.updateFrame({ enabled: false })
}

onMounted(loadFrames)
</script>

<template>
  <div v-if="editor.project">
    <div class="field-row">
      <label>Cadre autour de la vidéo</label>
      <ToggleSwitch :model-value="frame.enabled" @update:model-value="editor.updateFrame({ enabled: $event })" />
    </div>

    <div class="frame-grid" :class="{ disabled: !frame.enabled }">
      <button
        v-for="preset in frames"
        :key="preset.id"
        type="button"
        class="frame-choice"
        :class="{ selected: preset.id === frame.frame_id }"
        @click="editor.updateFrame({ enabled: true, frame_id: preset.id })"
      >
        <img :src="framesApi.imageUrl(preset.id)" :alt="preset.label" />
        <span>{{ preset.label }}</span>
        <Button
          v-if="!preset.builtin"
          icon="pi pi-trash"
          text
          rounded
          size="small"
          severity="danger"
          class="remove"
          aria-label="Supprimer ce cadre"
          @click.stop="removeFrame(preset.id)"
        />
      </button>
    </div>

    <Button
      label="Importer mon cadre (PNG)"
      icon="pi pi-upload"
      severity="secondary"
      size="small"
      :loading="isUploading"
      @click="fileInput?.click()"
    />
    <input ref="fileInput" type="file" accept="image/png" hidden @change="uploadFrame(($event.target as HTMLInputElement).files)" />
    <p class="muted small">
      Une image PNG au centre transparent. Les coins gardent leur forme, les bords s'étirent sur toute la vidéo.
    </p>
    <Message v-if="uploadError" severity="error" size="small">{{ uploadError }}</Message>
  </div>
</template>

<style scoped>
.frame-grid {
  display: grid;
  grid-template-columns: repeat(2, 1fr);
  gap: 0.5rem;
  margin-bottom: 0.75rem;
}

.frame-grid.disabled {
  opacity: 0.45;
}

.frame-choice {
  position: relative;
  display: flex;
  flex-direction: column;
  gap: 0.3rem;
  padding: 0.4rem;
  border: 2px solid var(--border-subtle);
  border-radius: 8px;
  background: repeating-conic-gradient(#2a2a30 0% 25%, #1f1f23 0% 50%) 50% / 16px 16px;
  color: inherit;
  font: inherit;
  font-size: 0.75rem;
  cursor: pointer;
}

.frame-choice.selected {
  border-color: var(--twitch-purple);
}

.frame-choice img {
  width: 100%;
  aspect-ratio: 4 / 3;
  object-fit: contain;
}

.remove {
  position: absolute;
  top: 0.1rem;
  right: 0.1rem;
}

.small {
  font-size: 0.8rem;
}
</style>
