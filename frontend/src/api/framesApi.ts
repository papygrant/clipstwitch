import { requestJson } from './http'
import type { FramePreset } from '@/domain/types'

const BASE = '/api/frames'

export const framesApi = {
  list: () => requestJson<FramePreset[]>(BASE),

  upload(file: File, label: string): Promise<FramePreset> {
    const form = new FormData()
    form.append('image', file)
    form.append('label', label)
    return requestJson<FramePreset>(BASE, { method: 'POST', body: form })
  },

  remove: (frameId: string) => requestJson<void>(`${BASE}/${frameId}`, { method: 'DELETE' }),

  imageUrl: (frameId: string) => `${BASE}/${frameId}/image.png`,
}
