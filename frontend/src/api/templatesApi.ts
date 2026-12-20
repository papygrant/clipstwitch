import { requestJson } from './http'
import type { LayoutTemplate, Project, TemplateParts } from '@/domain/types'

const BASE = '/api/templates'

export const templatesApi = {
  list: () => requestJson<LayoutTemplate[]>(BASE),

  createFromProject: (projectId: string, name: string, parts: TemplateParts, sceneId?: string) =>
    requestJson<LayoutTemplate>(BASE, {
      method: 'POST',
      body: JSON.stringify({ project_id: projectId, name, parts, scene_id: sceneId ?? null }),
    }),

  rename: (templateId: string, name: string) =>
    requestJson<LayoutTemplate>(`${BASE}/${templateId}`, { method: 'PATCH', body: JSON.stringify({ name }) }),

  remove: (templateId: string) => requestJson<void>(`${BASE}/${templateId}`, { method: 'DELETE' }),

  /** Apply the template to a project; returns the updated project. */
  applyToProject: (templateId: string, projectId: string) =>
    requestJson<Project>(`${BASE}/${templateId}/applications`, {
      method: 'POST',
      body: JSON.stringify({ project_id: projectId }),
    }),
}
