import { onBeforeUnmount, watch, type WatchSource } from 'vue'
import { useEditorStore } from '@/stores/editorStore'

const REFRESH_DELAY_MS = 600

/**
 * An image drawn by the backend exactly as in the export (banner, frame, text cards). It is
 * reloaded a moment after the settings it depends on change, once they are saved.
 */
export function useServerImage(
  settings: WatchSource,
  urlFor: (projectId: string, version: string) => string,
  onLoad: () => void,
): HTMLImageElement {
  const editor = useEditorStore()
  const image = new Image()
  image.onload = onLoad
  let refreshTimer: ReturnType<typeof setTimeout> | undefined

  watch(
    settings,
    () => {
      clearTimeout(refreshTimer)
      refreshTimer = setTimeout(async () => {
        if (!editor.project) return
        await editor.flushSave()
        image.src = urlFor(editor.project.id, editor.project.updated_at)
      }, REFRESH_DELAY_MS)
    },
    { immediate: true, deep: true },
  )
  onBeforeUnmount(() => clearTimeout(refreshTimer))
  return image
}
