<script setup lang="ts">
import { onMounted, ref } from 'vue'
import Button from 'primevue/button'
import Message from 'primevue/message'
import { mediaApi } from '@/api/mediaApi'
import type { MediaAsset, MediaKind } from '@/domain/types'

/** Pick one of the user's images or sounds, or import a new one. */
const props = defineProps<{ kind: MediaKind; selectedId: string }>()
const emit = defineEmits<{ select: [asset: MediaAsset] }>()

const assets = ref<MediaAsset[]>([])
const fileInput = ref<HTMLInputElement | null>(null)
const isUploading = ref(false)
const error = ref<string | null>(null)
const ACCEPT = { image: 'image/*', sound: 'audio/*,.mp3,.wav,.ogg,.m4a' }

async function load(): Promise<void> {
  assets.value = await mediaApi.list(props.kind)
}

async function upload(files: FileList | null): Promise<void> {
  const file = files?.[0]
  if (!file) return
  isUploading.value = true
  error.value = null
  try {
    const asset = await mediaApi.upload(file)
    await load()
    emit('select', asset)
  } catch (uploadError) {
    error.value = uploadError instanceof Error ? uploadError.message : String(uploadError)
  } finally {
    isUploading.value = false
    if (fileInput.value) fileInput.value.value = ''
  }
}

async function remove(asset: MediaAsset): Promise<void> {
  await mediaApi.remove(asset.id)
  await load()
}

function preview(asset: MediaAsset): void {
  void new Audio(mediaApi.fileUrl(asset.id)).play()
}

onMounted(load)
</script>

<template>
  <div class="media-picker">
    <div class="media-grid">
      <button
        v-for="asset in assets"
        :key="asset.id"
        type="button"
        class="media-choice"
        :class="{ selected: asset.id === props.selectedId }"
        @click="emit('select', asset)"
      >
        <img v-if="asset.kind === 'image'" :src="mediaApi.fileUrl(asset.id)" :alt="asset.label" />
        <i v-else class="pi pi-volume-up sound-icon" />
        <span>{{ asset.label }}</span>
        <span class="actions">
          <Button
            v-if="asset.kind === 'sound'"
            icon="pi pi-play"
            text
            rounded
            size="small"
            aria-label="Écouter"
            @click.stop="preview(asset)"
          />
          <Button icon="pi pi-trash" text rounded size="small" severity="danger" aria-label="Supprimer" @click.stop="remove(asset)" />
        </span>
      </button>
    </div>
    <Button
      :label="props.kind === 'image' ? 'Importer une image' : 'Importer un son'"
      icon="pi pi-upload"
      severity="secondary"
      size="small"
      :loading="isUploading"
      @click="fileInput?.click()"
    />
    <input ref="fileInput" type="file" :accept="ACCEPT[props.kind]" hidden @change="upload(($event.target as HTMLInputElement).files)" />
    <Message v-if="error" severity="error" size="small" class="error">{{ error }}</Message>
  </div>
</template>

<style scoped>
.media-picker {
  margin-bottom: 1rem;
}

.media-grid {
  display: grid;
  grid-template-columns: repeat(2, 1fr);
  gap: 0.5rem;
  margin-bottom: 0.75rem;
}

.media-choice {
  position: relative;
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 0.3rem;
  padding: 0.4rem;
  border: 2px solid var(--border-subtle);
  border-radius: 8px;
  background: var(--surface-raised);
  color: inherit;
  font: inherit;
  font-size: 0.75rem;
  cursor: pointer;
  word-break: break-word;
}

.media-choice.selected {
  border-color: var(--twitch-purple);
}

.media-choice img {
  width: 100%;
  height: 70px;
  object-fit: contain;
}

.sound-icon {
  font-size: 1.6rem;
  padding: 0.6rem;
}

.actions {
  display: flex;
}

.error {
  margin-top: 0.5rem;
}
</style>
