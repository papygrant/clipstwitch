<script setup lang="ts">
import { ref } from 'vue'
import Button from 'primevue/button'
import ProgressSpinner from 'primevue/progressspinner'

const emit = defineEmits<{ fileSelected: [file: File] }>()
defineProps<{ uploading: boolean }>()

const fileInput = ref<HTMLInputElement | null>(null)
const isDraggingOver = ref(false)

function selectFile(files: FileList | null | undefined): void {
  const file = files?.[0]
  if (file) emit('fileSelected', file)
}

function onDrop(event: DragEvent): void {
  isDraggingOver.value = false
  selectFile(event.dataTransfer?.files)
}
</script>

<template>
  <div
    class="drop-zone"
    :class="{ dragging: isDraggingOver }"
    @dragover.prevent="isDraggingOver = true"
    @dragleave="isDraggingOver = false"
    @drop.prevent="onDrop"
  >
    <template v-if="uploading">
      <ProgressSpinner style="width: 48px; height: 48px" />
      <p>Import de la vidéo…</p>
    </template>
    <template v-else>
      <i class="pi pi-cloud-upload drop-icon" />
      <p>Glisse ici un clip ou une VOD horizontale (MP4, MOV, MKV…)</p>
      <Button label="Choisir une vidéo" icon="pi pi-folder-open" @click="fileInput?.click()" />
      <input
        ref="fileInput"
        type="file"
        accept="video/*"
        hidden
        @change="selectFile(($event.target as HTMLInputElement).files)"
      />
    </template>
  </div>
</template>

<style scoped>
.drop-zone {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 0.75rem;
  padding: 2.5rem 1rem;
  border: 2px dashed var(--border-subtle);
  border-radius: 12px;
  background: var(--surface-panel);
  text-align: center;
  transition: border-color 0.15s;
}

.drop-zone.dragging {
  border-color: var(--twitch-purple);
}

.drop-icon {
  font-size: 2.5rem;
  color: var(--twitch-purple);
}
</style>
