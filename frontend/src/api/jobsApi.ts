import { requestJson } from './http'
import type { Job } from '@/domain/types'

export const jobsApi = {
  get: (jobId: string) => requestJson<Job>(`/api/jobs/${jobId}`),
}
