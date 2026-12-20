import { defineStore } from 'pinia'
import { ref } from 'vue'
import { templatesApi } from '@/api/templatesApi'
import type { LayoutTemplate, TemplateParts } from '@/domain/types'

/** The user's saved layout templates, shared by every screen that offers them. */
export const useTemplateStore = defineStore('templates', () => {
  const templates = ref<LayoutTemplate[]>([])

  async function refresh(): Promise<void> {
    templates.value = await templatesApi.list()
  }

  async function saveFromProject(
    projectId: string,
    name: string,
    parts: TemplateParts,
    sceneId?: string,
  ): Promise<LayoutTemplate> {
    const template = await templatesApi.createFromProject(projectId, name, parts, sceneId)
    await refresh()
    return template
  }

  async function rename(templateId: string, name: string): Promise<void> {
    await templatesApi.rename(templateId, name)
    await refresh()
  }

  async function remove(templateId: string): Promise<void> {
    await templatesApi.remove(templateId)
    await refresh()
  }

  return { templates, refresh, saveFromProject, rename, remove }
})
