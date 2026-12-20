import { requestJson } from './http'
import type { MediaAsset, MediaKind } from '@/domain/types'

const BASE = '/api/media'

export const mediaApi = {
  list: (kind?: MediaKind) => requestJson<MediaAsset[]>(kind ? `${BASE}?kind=${kind}` : BASE),

  upload(file: File): Promise<MediaAsset> {
    const form = new FormData()
    form.append('file', file)
    form.append('label', file.name.replace(/\.[^.]+$/, ''))
    return requestJson<MediaAsset>(BASE, { method: 'POST', body: form })
  },

  remove: (mediaId: string) => requestJson<void>(`${BASE}/${mediaId}`, { method: 'DELETE' }),

  fileUrl: (mediaId: string) => `${BASE}/${mediaId}/file`,
}
