<script setup lang="ts">
import Button from 'primevue/button'
import { formatTime } from '@/domain/formatTime'
import type { Project } from '@/domain/types'

defineProps<{ project: Project }>()
defineEmits<{ open: []; delete: [] }>()
</script>

<template>
  <article class="project-card panel">
    <div class="project-info" @click="$emit('open')">
      <h3>{{ project.name }}</h3>
      <p class="muted">
        {{ formatTime(project.source.duration_seconds) }} · {{ project.source.width }}×{{ project.source.height }} ·
        {{ project.scenes.length }} scène(s) · {{ project.subtitles.length }} sous-titre(s)
      </p>
      <p class="muted small">Créé le {{ new Date(project.created_at).toLocaleString('fr-FR') }}</p>
    </div>
    <div class="project-actions">
      <Button label="Ouvrir" icon="pi pi-pencil" @click="$emit('open')" />
      <Button
        icon="pi pi-trash"
        severity="danger"
        text
        aria-label="Supprimer"
        v-tooltip.top="'Supprimer'"
        @click="$emit('delete')"
      />
    </div>
  </article>
</template>

<style scoped>
.project-card {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 1rem;
}

.project-info {
  cursor: pointer;
}

h3 {
  margin: 0 0 0.3rem;
}

p {
  margin: 0.15rem 0;
}

.small {
  font-size: 0.8rem;
}

.project-actions {
  display: flex;
  gap: 0.25rem;
}
</style>
