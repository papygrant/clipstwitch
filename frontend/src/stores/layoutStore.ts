import { defineStore } from 'pinia'
import { ref } from 'vue'
import { layoutsApi } from '@/api/layoutsApi'
import type { SafeZone, VerticalLayout } from '@/domain/types'

/** Layout presets and platform safe zones, loaded once from the backend. */
export const useLayoutStore = defineStore('layouts', () => {
  const layouts = ref<VerticalLayout[]>([])
  const safeZones = ref<SafeZone[]>([])
  let loading: Promise<void> | null = null

  function ensureLoaded(): Promise<void> {
    loading ??= Promise.all([layoutsApi.list(), layoutsApi.safeZones()]).then(([loadedLayouts, loadedZones]) => {
      layouts.value = loadedLayouts
      safeZones.value = loadedZones
    })
    return loading
  }

  function layoutById(layoutId: string): VerticalLayout | undefined {
    return layouts.value.find((layout) => layout.id === layoutId)
  }

  return { layouts, safeZones, ensureLoaded, layoutById }
})
