<script setup lang="ts">
import { onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import { useConfirm } from 'primevue/useconfirm'
import { useToast } from 'primevue/usetoast'
import { projectsApi } from '@/api/projectsApi'
import type { Project } from '@/domain/types'
import ProjectUploader from '@/components/projects/ProjectUploader.vue'
import ProjectCard from '@/components/projects/ProjectCard.vue'
import ClipLinkImporter from '@/components/projects/ClipLinkImporter.vue'

const router = useRouter()
const toast = useToast()
const confirm = useConfirm()

const projects = ref<Project[]>([])
const isUploading = ref(false)

async function loadProjects(): Promise<void> {
  try {
    projects.value = await projectsApi.list()
  } catch (error) {
    toast.add({ severity: 'error', summary: 'Serveur injoignable', detail: String(error), life: 6000 })
  }
}

function openNewProject(projectId: string): Promise<unknown> {
  // A new project starts with the automatic cam detection.
  return router.push({ name: 'editor', params: { projectId }, query: { analyse: '1' } })
}

async function importVideo(file: File): Promise<void> {
  isUploading.value = true
  try {
    const project = await projectsApi.upload(file)
    await openNewProject(project.id)
  } catch (error) {
    toast.add({ severity: 'error', summary: 'Import impossible', detail: String(error), life: 6000 })
  } finally {
    isUploading.value = false
  }
}

function confirmDelete(project: Project): void {
  confirm.require({
    header: 'Supprimer le projet ?',
    message: `Le projet « ${project.name} » sera retiré de la liste. Tes vidéos (horizontale et exports) restent dans leurs dossiers.`,
    acceptProps: { label: 'Supprimer', severity: 'danger' },
    rejectProps: { label: 'Annuler', severity: 'secondary', outlined: true },
    accept: async () => {
      await projectsApi.remove(project.id)
      await loadProjects()
    },
  })
}

onMounted(loadProjects)
</script>

<template>
  <section class="projects-view">
    <ProjectUploader :uploading="isUploading" @file-selected="importVideo" />
    <ClipLinkImporter @imported="openNewProject" />
    <h2>Mes projets</h2>
    <p v-if="projects.length === 0" class="muted">Aucun projet pour l'instant : importe ton premier clip.</p>
    <div class="project-list">
      <ProjectCard
        v-for="project in projects"
        :key="project.id"
        :project="project"
        @open="router.push({ name: 'editor', params: { projectId: project.id } })"
        @delete="confirmDelete(project)"
      />
    </div>
  </section>
</template>

<style scoped>
.projects-view {
  max-width: 900px;
  margin: 0 auto;
}

.project-list {
  display: flex;
  flex-direction: column;
  gap: 0.75rem;
}
</style>
