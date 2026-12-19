import { requestJson } from './http'
import type { StoragePreferences } from '@/domain/types'

export const preferencesApi = {
  get: () => requestJson<StoragePreferences>('/api/preferences'),
  update: (preferences: StoragePreferences) =>
    requestJson<StoragePreferences>('/api/preferences', { method: 'PUT', body: JSON.stringify(preferences) }),
}
