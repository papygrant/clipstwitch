import { requestJson } from './http'
import type { Job, Project, ProjectEdit } from '@/domain/types'

const BASE = '/api/projects'

export const projectsApi = {
  list: () => requestJson<Project[]>(BASE),

  get: (projectId: string) => requestJson<Project>(`${BASE}/${projectId}`),

  upload(file: File): Promise<Project> {
    const form = new FormData()
    form.append('video', file)
    return requestJson<Project>(BASE, { method: 'POST', body: form })
  },

  importFromUrl: (url: string) =>
    requestJson<Job>(`${BASE}/import-url`, { method: 'POST', body: JSON.stringify({ url }) }),

  update: (projectId: string, edit: ProjectEdit) =>
    requestJson<Project>(`${BASE}/${projectId}`, { method: 'PATCH', body: JSON.stringify(edit) }),

  remove: (projectId: string) => requestJson<void>(`${BASE}/${projectId}`, { method: 'DELETE' }),

  startAnalysis: (projectId: string) => requestJson<Job>(`${BASE}/${projectId}/analysis`, { method: 'POST' }),

  startTranscription: (projectId: string) =>
    requestJson<Job>(`${BASE}/${projectId}/transcription`, { method: 'POST' }),

  startRender: (projectId: string) => requestJson<Job>(`${BASE}/${projectId}/renders`, { method: 'POST' }),

  sourceUrl: (projectId: string) => `${BASE}/${projectId}/source`,

  /** Banner + frame drawn over the video, exactly as in the export. */
  overlayUrl: (projectId: string, version: string) =>
    `${BASE}/${projectId}/overlay.png?v=${encodeURIComponent(version)}`,

  /** The intro text image, exactly as in the export. */
  introTextUrl: (projectId: string, version: string) =>
    `${BASE}/${projectId}/intro.png?v=${encodeURIComponent(version)}`,

  /** Picture of a text effect, rendered by the backend like in the export. */
  effectImageUrl: (projectId: string, effectId: string, version: string) =>
    `${BASE}/${projectId}/effects/${effectId}/image.png?v=${encodeURIComponent(version)}`,

  exportUrl: (projectId: string, exportId: string) => `${BASE}/${projectId}/exports/${exportId}`,
}
