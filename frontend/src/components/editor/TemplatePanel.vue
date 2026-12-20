<script setup lang="ts">
import { computed, onMounted, reactive, ref } from 'vue'
import Button from 'primevue/button'
import Checkbox from 'primevue/checkbox'
import InputText from 'primevue/inputtext'
import Message from 'primevue/message'
import Tag from 'primevue/tag'
import type { LayoutTemplate, TemplatePartName, TemplateParts } from '@/domain/types'
import { useEditorStore } from '@/stores/editorStore'
import { usePlayerStore } from '@/stores/playerStore'
import { useTemplateStore } from '@/stores/templateStore'

const PART_LABELS: Record<TemplatePartName, string> = {
  crop_placement: 'Cadres de capture (cam, jeu et captures en plus)',
  branding: 'Bandeau de la chaîne',
  frame: 'Cadre autour de la vidéo',
  intro_text: "Texte d'intro",
  end_screen: 'Écran de fin',
  audio: 'Son (musique, volume)',
}
const PART_NAMES = Object.keys(PART_LABELS) as TemplatePartName[]

const editor = useEditorStore()
const player = usePlayerStore()
const templateStore = useTemplateStore()

const newTemplateName = ref('')
const partsToSave = reactive<TemplateParts>({
  crop_placement: true,
  branding: true,
  frame: true,
  intro_text: true,
  end_screen: true,
  audio: true,
})
const canSave = computed(
  () => newTemplateName.value.trim().length > 0 && PART_NAMES.some((part) => partsToSave[part]),
)
const busyTemplateId = ref<string | null>(null)
const isSaving = ref(false)
const renamingTemplateId = ref<string | null>(null)
const renamedName = ref('')
const feedback = ref<{ severity: 'success' | 'error'; text: string } | null>(null)

function savedPartLabels(template: LayoutTemplate): string[] {
  return PART_NAMES.filter((part) => template[part] !== null).map((part) => PART_LABELS[part])
}

async function runWithFeedback(action: () => Promise<string>): Promise<void> {
  feedback.value = null
  try {
    feedback.value = { severity: 'success', text: await action() }
  } catch (error) {
    feedback.value = { severity: 'error', text: error instanceof Error ? error.message : String(error) }
  }
}

async function saveTemplate(): Promise<void> {
  if (!editor.project || !canSave.value) return
  const projectId = editor.project.id
  const currentScene = editor.sceneAt(player.currentTime)
  isSaving.value = true
  await runWithFeedback(async () => {
    await editor.flushSave()
    const template = await templateStore.saveFromProject(
      projectId,
      newTemplateName.value,
      { ...partsToSave },
      currentScene?.id,
    )
    newTemplateName.value = ''
    return `Modèle « ${template.name} » enregistré.`
  })
  isSaving.value = false
}

async function applyTemplate(template: LayoutTemplate): Promise<void> {
  busyTemplateId.value = template.id
  await runWithFeedback(async () => {
    await editor.applyTemplate(template.id)
    return `Modèle « ${template.name} » appliqué à ce clip.`
  })
  busyTemplateId.value = null
}

function startRenaming(template: LayoutTemplate): void {
  renamingTemplateId.value = template.id
  renamedName.value = template.name
}

async function confirmRenaming(templateId: string): Promise<void> {
  const name = renamedName.value.trim()
  renamingTemplateId.value = null
  if (!name) return
  await runWithFeedback(async () => {
    await templateStore.rename(templateId, name)
    return 'Modèle renommé.'
  })
}

async function removeTemplate(template: LayoutTemplate): Promise<void> {
  await runWithFeedback(async () => {
    await templateStore.remove(template.id)
    return `Modèle « ${template.name} » supprimé.`
  })
}

onMounted(() => void templateStore.refresh())
</script>

<template>
  <div v-if="editor.project" class="template-panel">
    <h3 class="section-title">Mes modèles</h3>
    <p v-if="templateStore.templates.length === 0" class="muted small">
      Aucun modèle pour l'instant. Règle un clip, puis enregistre sa mise en page ci-dessous pour la
      réutiliser sur tes prochains clips.
    </p>
    <ul class="template-list">
      <li v-for="template in templateStore.templates" :key="template.id" class="template-item">
        <div class="template-header">
          <InputText
            v-if="renamingTemplateId === template.id"
            v-model="renamedName"
            size="small"
            class="rename-input"
            autofocus
            @keydown.enter="confirmRenaming(template.id)"
            @keydown.escape="renamingTemplateId = null"
            @blur="confirmRenaming(template.id)"
          />
          <strong v-else class="template-name">{{ template.name }}</strong>
          <Button
            icon="pi pi-pencil"
            text
            rounded
            size="small"
            aria-label="Renommer"
            v-tooltip.bottom="'Renommer'"
            @click="startRenaming(template)"
          />
          <Button
            icon="pi pi-trash"
            text
            rounded
            size="small"
            severity="danger"
            aria-label="Supprimer"
            v-tooltip.bottom="'Supprimer'"
            @click="removeTemplate(template)"
          />
        </div>
        <div class="template-parts">
          <Tag v-for="label in savedPartLabels(template)" :key="label" :value="label" severity="secondary" />
        </div>
        <Button
          label="Appliquer à ce clip"
          icon="pi pi-check"
          size="small"
          :loading="busyTemplateId === template.id"
          @click="applyTemplate(template)"
        />
      </li>
    </ul>

    <h3 class="section-title">Enregistrer la mise en page actuelle</h3>
    <InputText
      v-model="newTemplateName"
      placeholder="Nom du modèle (ex. Cam en bas à droite)"
      class="full-width"
      maxlength="80"
      @keydown.enter="saveTemplate"
    />
    <div class="part-choices">
      <label v-for="part in PART_NAMES" :key="part" class="part-choice">
        <Checkbox v-model="partsToSave[part]" binary />
        <span>{{ PART_LABELS[part] }}</span>
      </label>
    </div>
    <p class="muted small">
      Les cadres de capture sont pris dans la scène affichée en ce moment. Appliquer le modèle les
      place sur toutes les scènes du clip.
    </p>
    <Button
      label="Enregistrer le modèle"
      icon="pi pi-save"
      :disabled="!canSave"
      :loading="isSaving"
      @click="saveTemplate"
    />

    <Message v-if="feedback" :severity="feedback.severity" size="small" class="feedback">
      {{ feedback.text }}
    </Message>
  </div>
</template>

<style scoped>
.section-title {
  margin: 0.5rem 0 0.9rem;
}

.section-title:not(:first-child) {
  margin-top: 1.5rem;
}

.template-list {
  list-style: none;
  margin: 0;
  padding: 0;
  display: flex;
  flex-direction: column;
  gap: 0.6rem;
}

.template-item {
  display: flex;
  flex-direction: column;
  gap: 0.5rem;
  padding: 0.6rem 0.75rem;
  border: 1px solid var(--border-subtle);
  border-radius: 8px;
}

.template-header {
  display: flex;
  align-items: center;
  gap: 0.25rem;
}

.template-name {
  flex: 1;
}

.rename-input {
  flex: 1;
}

.template-parts {
  display: flex;
  flex-wrap: wrap;
  gap: 0.3rem;
}

.template-parts :deep(.p-tag) {
  font-size: 0.7rem;
}

.full-width {
  width: 100%;
}

.part-choices {
  display: flex;
  flex-direction: column;
  gap: 0.45rem;
  margin: 0.8rem 0 0.4rem;
}

.part-choice {
  display: flex;
  align-items: center;
  gap: 0.5rem;
  cursor: pointer;
}

.small {
  font-size: 0.8rem;
}

.feedback {
  margin-top: 0.75rem;
}
</style>
