// Pure functions to edit the list of scenes. The store applies them; tests cover them.
import { FULL_FRAME, centeredRect, fitAspectRatio } from './geometry'
import type { Scene, SceneLayout, SourceVideo, VerticalLayout } from './types'

const MINIMUM_SCENE_SECONDS = 0.2

export function findSceneIndexAt(scenes: Scene[], timeSeconds: number): number {
  const index = scenes.findIndex((scene) => timeSeconds >= scene.start_seconds && timeSeconds < scene.end_seconds)
  return index === -1 ? scenes.length - 1 : index
}

/** Cut the scene under ``timeSeconds`` in two; both halves keep the same framing. */
export function splitSceneAt(scenes: Scene[], timeSeconds: number, newId: () => string): Scene[] {
  const index = findSceneIndexAt(scenes, timeSeconds)
  const scene = scenes[index]
  if (!scene) return scenes
  const tooCloseToEdge =
    timeSeconds - scene.start_seconds < MINIMUM_SCENE_SECONDS ||
    scene.end_seconds - timeSeconds < MINIMUM_SCENE_SECONDS
  if (tooCloseToEdge) return scenes
  const firstHalf: Scene = { ...scene, end_seconds: timeSeconds }
  const copy = structuredClone(scene)
  const secondHalf: Scene = {
    ...copy,
    id: newId(),
    start_seconds: timeSeconds,
    // Each half has its own captures, so that they can be moved separately.
    extra_captures: copy.extra_captures.map((capture) => ({ ...capture, id: newId() })),
  }
  return [...scenes.slice(0, index), firstHalf, secondHalf, ...scenes.slice(index + 1)]
}

/** Remove a scene; its time range goes to the previous scene (or the next one for the first). */
export function removeScene(scenes: Scene[], sceneId: string): Scene[] {
  if (scenes.length <= 1) return scenes
  const index = scenes.findIndex((scene) => scene.id === sceneId)
  if (index === -1) return scenes
  const removed = scenes[index]!
  const remaining = scenes.filter((scene) => scene.id !== sceneId)
  if (index === 0) {
    remaining[0] = { ...remaining[0]!, start_seconds: removed.start_seconds }
  } else {
    remaining[index - 1] = { ...remaining[index - 1]!, end_seconds: removed.end_seconds }
  }
  return remaining
}

/** Switch a scene between "cam + game" and "single crop", with sensible default crops. */
export function changeSceneLayout(
  scene: Scene,
  layout: SceneLayout,
  source: SourceVideo,
  verticalLayout: VerticalLayout,
): Scene {
  if (scene.layout === layout) return scene
  const sourceAspectRatio = source.width / source.height
  const slot = layout === 'split' ? verticalLayout.game_slot : verticalLayout.single_slot
  const gameCrop = fitAspectRatio(FULL_FRAME, slot.width / slot.height, sourceAspectRatio)
  const camAspectRatio = verticalLayout.cam_slot.width / verticalLayout.cam_slot.height
  const defaultCam = fitAspectRatio(centeredRect(0.15, 0.8, 0.3, 0.3), camAspectRatio, sourceAspectRatio)
  return {
    ...scene,
    layout,
    game_crop: gameCrop,
    cam_crop: layout === 'split' ? (scene.cam_crop ?? defaultCam) : null,
  }
}
