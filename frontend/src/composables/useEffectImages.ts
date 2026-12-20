import { onBeforeUnmount, shallowRef, watch } from 'vue'
import { mediaApi } from '@/api/mediaApi'
import { projectsApi } from '@/api/projectsApi'
import type { OverlayEffectImages } from '@/preview/effects/overlayEffects'
import type { Effect } from '@/domain/types'
import { useEditorStore } from '@/stores/editorStore'

const REFRESH_DELAY_MS = 500

/**
 * Pictures of the text, sticker and replay ("REPLAY" label) effects for the preview. Texts and
 * labels are drawn by the backend (same image as in the export), so they are reloaded after the
 * project is saved.
 */
export function useEffectImages() {
  const editor = useEditorStore()
  const images = shallowRef<OverlayEffectImages>(new Map())
  // Effect settings each picture was made from, to reload only what changed.
  const loadedVersions = new Map<string, string>()
  let refreshTimer: ReturnType<typeof setTimeout> | undefined

  function pictureVersion(effect: Effect): string {
    return JSON.stringify({ ...effect, start_seconds: 0, duration_seconds: 0 })
  }

  async function refresh(): Promise<void> {
    const project = editor.project
    if (!project) return
    const canvasWidth = editor.verticalLayout?.canvas_width ?? 1080
    const pictureEffects = project.effects.filter(
      (effect) => effect.kind === 'text' || effect.kind === 'sticker' || (effect.kind === 'replay' && effect.show_label),
    )
    const changed = pictureEffects.filter((effect) => loadedVersions.get(effect.id) !== pictureVersion(effect))
    if (changed.some((effect) => effect.kind !== 'sticker')) await editor.flushSave()

    const next: OverlayEffectImages = new Map()
    for (const effect of pictureEffects) {
      const previous = images.value.get(effect.id)
      if (previous && !changed.includes(effect)) {
        next.set(effect.id, previous)
        continue
      }
      const image = new Image()
      const entry = { image, width: 0, height: 0 }
      image.onload = () => {
        // A text or label image is already at its size in the video; a sticker is scaled to its width.
        entry.width = effect.kind === 'sticker' ? canvasWidth * effect.width_ratio : image.naturalWidth
        entry.height = (entry.width * image.naturalHeight) / image.naturalWidth
      }
      image.src =
        effect.kind === 'sticker'
          ? mediaApi.fileUrl(effect.media_id)
          : projectsApi.effectImageUrl(project.id, effect.id, project.updated_at)
      next.set(effect.id, entry)
      loadedVersions.set(effect.id, pictureVersion(effect))
    }
    images.value = next
  }

  watch(
    () => editor.project?.effects,
    () => {
      clearTimeout(refreshTimer)
      refreshTimer = setTimeout(() => void refresh(), REFRESH_DELAY_MS)
    },
    { immediate: true, deep: true },
  )
  onBeforeUnmount(() => clearTimeout(refreshTimer))

  return images
}
