import { requestJson } from './http'
import type { SafeZone, VerticalLayout } from '@/domain/types'

export const layoutsApi = {
  list: () => requestJson<VerticalLayout[]>('/api/layouts'),
  safeZones: () => requestJson<SafeZone[]>('/api/layouts/safe-zones'),
}
