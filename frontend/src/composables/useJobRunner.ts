import { computed, onBeforeUnmount, ref } from 'vue'
import { jobsApi } from '@/api/jobsApi'
import type { Job } from '@/domain/types'

const POLL_INTERVAL_MS = 700

/** Starts a background job on the backend and follows it until it finishes. */
export function useJobRunner(onSucceeded?: (job: Job) => void | Promise<void>) {
  const job = ref<Job | null>(null)
  const startError = ref<string | null>(null)
  let pollTimer: ReturnType<typeof setTimeout> | undefined

  const isRunning = computed(() => job.value?.status === 'queued' || job.value?.status === 'running')
  const progressPercent = computed(() => Math.round((job.value?.progress ?? 0) * 100))
  const failure = computed(() => startError.value ?? (job.value?.status === 'failed' ? job.value.error : null))

  async function run(startJob: () => Promise<Job>): Promise<void> {
    startError.value = null
    try {
      job.value = await startJob()
      schedulePoll()
    } catch (error) {
      startError.value = error instanceof Error ? error.message : String(error)
    }
  }

  function schedulePoll(): void {
    pollTimer = setTimeout(() => void poll(), POLL_INTERVAL_MS)
  }

  async function poll(): Promise<void> {
    if (!job.value) return
    try {
      job.value = await jobsApi.get(job.value.id)
    } catch (error) {
      startError.value = error instanceof Error ? error.message : String(error)
      return
    }
    if (isRunning.value) schedulePoll()
    else if (job.value.status === 'succeeded') await onSucceeded?.(job.value)
  }

  onBeforeUnmount(() => clearTimeout(pollTimer))

  return { job, isRunning, progressPercent, failure, run }
}
