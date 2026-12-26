import { defineStore } from 'pinia'
import { computed, ref } from 'vue'
import { projectsApi } from '@/api/projectsApi'
import { templatesApi } from '@/api/templatesApi'
import { changeSceneLayout, findSceneIndexAt, removeScene, splitSceneAt } from '@/domain/timeline'
import { sortEffects } from '@/domain/effects'
import { newExtraCapture } from '@/domain/extraCaptures'
import { trimBounds, type TrimBounds } from '@/domain/trim'
import type {
  AudioSettings,
  BrandingStyle,
  ClipTrim,
  Effect,
  EndScreen,
  ExtraCapture,
  FrameStyle,
  IntroText,
  NormalizedRect,
  SlotAlignment,
  Project,
  ProjectEdit,
  Scene,
  SceneLayout,
} from '@/domain/types'
import { useEditHistory } from './useEditHistory'
import { useLayoutStore } from './layoutStore'

const AUTOSAVE_DELAY_MS = 600

export const newShortId = () => crypto.randomUUID().replaceAll('-', '').slice(0, 12)

type EditableField = keyof ProjectEdit

/** What undo / redo restore. The name is left out: its text field has its own undo. */
export const UNDOABLE_FIELDS = [
  'scenes',
  'branding',
  'frame',
  'intro_text',
  'end_screen',
  'effects',
  'trim',
  'audio',
] as const satisfies readonly EditableField[]

/**
 * The project being edited. Every change goes through an action, is applied locally at once
 * (the interface stays instant), then only the changed fields are saved after a short pause.
 */
export const useEditorStore = defineStore('editor', () => {
  const project = ref<Project | null>(null)
  const saveState = ref<'saved' | 'pending' | 'saving' | 'error'>('saved')
  const saveError = ref<string | null>(null)
  const dirtyFields = new Set<EditableField>()
  let autosaveTimer: ReturnType<typeof setTimeout> | undefined

  const layoutStore = useLayoutStore()
  const verticalLayout = computed(() => (project.value ? layoutStore.layoutById(project.value.layout_id) : undefined))
  const sourceAspectRatio = computed(() =>
    project.value ? project.value.source.width / project.value.source.height : 16 / 9,
  )
  /** The exported part of the source. */
  const trim = computed<TrimBounds>(() =>
    project.value ? trimBounds(project.value.trim, project.value.source.duration_seconds) : { start: 0, end: 0 },
  )

  const history = useEditHistory(project, UNDOABLE_FIELDS, (restoredFields) => {
    for (const field of restoredFields) markDirty(field)
    if (selectedEffectId.value && !project.value?.effects.some((effect) => effect.id === selectedEffectId.value)) {
      selectedEffectId.value = null
    }
  })

  async function load(projectId: string): Promise<void> {
    await layoutStore.ensureLoaded()
    project.value = await projectsApi.get(projectId)
    dirtyFields.clear()
    saveState.value = 'saved'
    history.reset()
  }

  /** Reload after a background job changed the project on the server (it can be undone). */
  async function reload(): Promise<void> {
    if (!project.value) return
    await flushSave()
    const before = history.snapshot()
    project.value = await projectsApi.get(project.value.id)
    history.recordExternalChange(before)
  }

  function sceneAt(timeSeconds: number): Scene | undefined {
    if (!project.value) return undefined
    return project.value.scenes[findSceneIndexAt(project.value.scenes, timeSeconds)]
  }

  // --- scenes -------------------------------------------------------------------

  function updateSceneCrop(sceneId: string, cropKind: 'cam_crop' | 'game_crop', crop: NormalizedRect): void {
    replaceScene(sceneId, (scene) => ({ ...scene, [cropKind]: crop }))
  }

  /** Moves the cam or the game inside its slot of the vertical video. */
  function updateSceneAlignment(
    sceneId: string,
    alignmentKind: 'cam_alignment' | 'game_alignment',
    alignment: SlotAlignment,
  ): void {
    replaceScene(sceneId, (scene) => ({ ...scene, [alignmentKind]: alignment }))
  }

  // --- extra captures (one more part of the source, placed anywhere) ----------------------

  function addExtraCapture(sceneId: string): string {
    return history.asSingleStep(() => {
      const capture = newExtraCapture(newShortId())
      replaceScene(sceneId, (scene) => ({ ...scene, extra_captures: [...scene.extra_captures, capture] }))
      return capture.id
    })
  }

  function updateExtraCapture(sceneId: string, captureId: string, changes: Partial<ExtraCapture>): void {
    replaceScene(sceneId, (scene) => ({
      ...scene,
      extra_captures: scene.extra_captures.map((capture) =>
        capture.id === captureId ? { ...capture, ...changes } : capture,
      ),
    }))
  }

  function removeExtraCapture(sceneId: string, captureId: string): void {
    return history.asSingleStep(() => {
      replaceScene(sceneId, (scene) => ({
        ...scene,
        extra_captures: scene.extra_captures.filter((capture) => capture.id !== captureId),
      }))
    })
  }

  function setSceneLayout(sceneId: string, layout: SceneLayout): void {
    return history.asSingleStep(() => {
      const current = project.value
      const vertical = verticalLayout.value
      if (!current || !vertical) return
      replaceScene(sceneId, (scene) => changeSceneLayout(scene, layout, current.source, vertical))
    })
  }

  function splitAt(timeSeconds: number): void {
    return history.asSingleStep(() => {
      if (!project.value) return
      setScenes(splitSceneAt(project.value.scenes, timeSeconds, newShortId))
    })
  }

  function deleteScene(sceneId: string): void {
    return history.asSingleStep(() => {
      if (!project.value) return
      setScenes(removeScene(project.value.scenes, sceneId))
    })
  }

  function replaceScene(sceneId: string, transform: (scene: Scene) => Scene): void {
    if (!project.value) return
    setScenes(project.value.scenes.map((scene) => (scene.id === sceneId ? transform(scene) : scene)))
  }

  function setScenes(scenes: Scene[]): void {
    if (!project.value) return
    project.value.scenes = scenes
    markDirty('scenes')
  }

  // --- branding, frame and intro ------------------------------------------------------

  function updateBranding(changes: Partial<BrandingStyle>): void {
    if (!project.value) return
    project.value.branding = { ...project.value.branding, ...changes }
    markDirty('branding')
  }

  function updateFrame(changes: Partial<FrameStyle>): void {
    if (!project.value) return
    project.value.frame = { ...project.value.frame, ...changes }
    markDirty('frame')
  }

  function updateIntroText(changes: Partial<IntroText>): void {
    if (!project.value) return
    project.value.intro_text = { ...project.value.intro_text, ...changes }
    markDirty('intro_text')
  }

  function updateEndScreen(changes: Partial<EndScreen>): void {
    if (!project.value) return
    project.value.end_screen = { ...project.value.end_screen, ...changes }
    markDirty('end_screen')
  }

  // --- trim and sound -------------------------------------------------------------------

  function setTrim(newTrim: ClipTrim): void {
    if (!project.value) return
    project.value.trim = newTrim
    markDirty('trim')
  }

  function updateAudio(changes: Partial<AudioSettings>): void {
    if (!project.value) return
    project.value.audio = { ...project.value.audio, ...changes }
    markDirty('audio')
  }

  // --- effects ----------------------------------------------------------------------

  const selectedEffectId = ref<string | null>(null)
  const selectedEffect = computed(
    () => project.value?.effects.find((effect) => effect.id === selectedEffectId.value) ?? null,
  )

  function setEffects(effects: Effect[]): void {
    if (!project.value) return
    project.value.effects = sortEffects(effects)
    markDirty('effects')
  }

  function addEffects(effects: Effect[]): void {
    return history.asSingleStep(() => {
      if (!project.value || effects.length === 0) return
      setEffects([...project.value.effects, ...effects])
      selectedEffectId.value = effects[0].id
    })
  }

  /** Change some settings of an effect (the kind never changes). */
  function updateEffect(effectId: string, changes: Partial<Effect>): void {
    if (!project.value) return
    setEffects(
      project.value.effects.map((effect) => (effect.id === effectId ? ({ ...effect, ...changes } as Effect) : effect)),
    )
  }

  function removeEffect(effectId: string): void {
    return history.asSingleStep(() => {
      if (!project.value) return
      setEffects(project.value.effects.filter((effect) => effect.id !== effectId))
      if (selectedEffectId.value === effectId) selectedEffectId.value = null
    })
  }

  function selectEffect(effectId: string | null): void {
    selectedEffectId.value = effectId
  }

  /** Apply a saved template: the server changes the project, which is then taken as is. */
  async function applyTemplate(templateId: string): Promise<void> {
    if (!project.value) return
    await flushSave()
    const before = history.snapshot()
    project.value = await templatesApi.applyToProject(templateId, project.value.id)
    history.recordExternalChange(before)
  }

  function rename(name: string): void {
    if (!project.value) return
    project.value.name = name
    markDirty('name')
  }

  // --- autosave -----------------------------------------------------------------------

  function markDirty(field: EditableField): void {
    history.noteChange(field)
    dirtyFields.add(field)
    saveState.value = 'pending'
    clearTimeout(autosaveTimer)
    autosaveTimer = setTimeout(() => void flushSave(), AUTOSAVE_DELAY_MS)
  }

  let inFlightSave: Promise<void> | null = null

  /** Save pending changes now. Resolves once everything changed so far is on the server. */
  async function flushSave(): Promise<void> {
    clearTimeout(autosaveTimer)
    // Callers rely on the server being up to date when this resolves (e.g. to reload a preview),
    // so wait for a save already running before deciding whether another one is needed.
    while (inFlightSave) await inFlightSave
    if (!project.value || dirtyFields.size === 0) return
    inFlightSave = saveDirtyFields(project.value).finally(() => (inFlightSave = null))
    await inFlightSave
  }

  async function saveDirtyFields(current: Project): Promise<void> {
    const edit: ProjectEdit = {}
    for (const field of dirtyFields) {
      Object.assign(edit, { [field]: current[field] })
    }
    dirtyFields.clear()
    saveState.value = 'saving'
    try {
      const saved = await projectsApi.update(current.id, edit)
      // The server may normalize the timeline (sorting, closing gaps): take its version,
      // unless the user changed scenes again during the request.
      if (!dirtyFields.has('scenes')) current.scenes = saved.scenes
      if (!dirtyFields.has('effects')) current.effects = saved.effects
      current.updated_at = saved.updated_at
      saveState.value = dirtyFields.size ? 'pending' : 'saved'
      saveError.value = null
    } catch (error) {
      for (const field of Object.keys(edit) as EditableField[]) dirtyFields.add(field)
      saveState.value = 'error'
      saveError.value = error instanceof Error ? error.message : String(error)
    }
  }

  return {
    project,
    saveState,
    saveError,
    verticalLayout,
    sourceAspectRatio,
    trim,
    canUndo: history.canUndo,
    canRedo: history.canRedo,
    undo: history.undo,
    redo: history.redo,
    load,
    reload,
    sceneAt,
    updateSceneCrop,
    updateSceneAlignment,
    addExtraCapture,
    updateExtraCapture,
    removeExtraCapture,
    setSceneLayout,
    splitAt,
    deleteScene,
    updateBranding,
    updateFrame,
    updateIntroText,
    updateEndScreen,
    setTrim,
    updateAudio,
    applyTemplate,
    selectedEffectId,
    selectedEffect,
    addEffects,
    updateEffect,
    removeEffect,
    selectEffect,
    rename,
    flushSave,
  }
})
