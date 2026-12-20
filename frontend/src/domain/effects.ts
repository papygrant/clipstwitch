// Editing rules for effects: what each kind is called, its defaults, and how to place them.
import type { ColorFilter, Effect, EffectKind, OverlayAnimation, Scene, ZoomTarget } from './types'

export type EffectFamily = 'image' | 'screen' | 'overlay' | 'sound' | 'time'

export interface EffectDescription {
  kind: EffectKind
  label: string
  icon: string
  family: EffectFamily
  hint: string
  defaultDuration: number
}

/** Every effect kind, in the order shown in the editor. */
export const EFFECT_CATALOG: EffectDescription[] = [
  { kind: 'zap', label: 'Zap', icon: 'pi pi-bolt', family: 'screen', hint: 'Changement de chaîne télé', defaultDuration: 0.7 },
  { kind: 'zoom', label: 'Zoom', icon: 'pi pi-search-plus', family: 'image', hint: 'Zoom sur le jeu ou la cam', defaultDuration: 1.5 },
  { kind: 'shake', label: 'Tremblement', icon: 'pi pi-wave-pulse', family: 'image', hint: "L'image tremble", defaultDuration: 0.6 },
  { kind: 'flash', label: 'Flash', icon: 'pi pi-sun', family: 'screen', hint: 'Éclair de couleur', defaultDuration: 0.35 },
  { kind: 'fade', label: 'Fondu', icon: 'pi pi-circle-fill', family: 'screen', hint: 'Passage au noir et retour', defaultDuration: 0.8 },
  { kind: 'color_filter', label: 'Filtre couleur', icon: 'pi pi-palette', family: 'image', hint: 'Noir et blanc, vintage…', defaultDuration: 3 },
  { kind: 'text', label: 'Texte animé', icon: 'pi pi-pencil', family: 'overlay', hint: 'Un mot qui apparaît', defaultDuration: 2 },
  { kind: 'sticker', label: 'Sticker', icon: 'pi pi-image', family: 'overlay', hint: 'Ton image par-dessus', defaultDuration: 2 },
  { kind: 'sound', label: 'Son', icon: 'pi pi-volume-up', family: 'sound', hint: 'Ton bruitage', defaultDuration: 1 },
  { kind: 'speed', label: 'Ralenti / accéléré', icon: 'pi pi-clock', family: 'time', hint: 'Change la vitesse', defaultDuration: 2 },
]

export function describeEffect(kind: EffectKind): EffectDescription {
  return EFFECT_CATALOG.find((description) => description.kind === kind)!
}

export const COLOR_FILTER_LABELS: Record<ColorFilter, string> = {
  black_and_white: 'Noir et blanc',
  vintage: 'Vintage',
  saturated: 'Couleurs vives',
  warm: 'Chaud',
  cold: 'Froid',
  contrast: 'Contrasté',
  negative: 'Négatif',
}

export const ANIMATION_LABELS: Record<OverlayAnimation, string> = {
  pop: 'Pop',
  slide: 'Glisse',
  fade: 'Fondu',
}

export const ZOOM_TARGET_LABELS: Record<ZoomTarget, string> = {
  game: 'Le jeu',
  cam: 'La cam',
  whole: "Toute l'image",
}

/** A new effect of `kind` at `startSeconds`, with default settings, kept inside the video. */
export function createEffect(
  kind: EffectKind,
  startSeconds: number,
  videoDuration: number,
  newId: () => string,
  mediaId = '',
): Effect {
  const description = describeEffect(kind)
  const start = Math.min(Math.max(startSeconds, 0), Math.max(videoDuration - 0.1, 0))
  const base = {
    id: newId(),
    start_seconds: start,
    duration_seconds: Math.min(description.defaultDuration, videoDuration - start),
  }
  const placement = { center_x: 0.5, center_y: 0.3, animation: 'pop' as const }
  switch (kind) {
    case 'zoom':
      return { ...base, kind, zoom_factor: 1.3, target: 'game', center_x: 0.5, center_y: 0.5, motion: 'punch' }
    case 'flash':
      return { ...base, kind, color: '#FFFFFF', intensity: 0.9 }
    case 'shake':
      return { ...base, kind, intensity: 5 }
    case 'color_filter':
      return { ...base, kind, color_filter: 'black_and_white' }
    case 'fade':
      return { ...base, kind, color: '#000000' }
    case 'zap':
      return { ...base, kind }
    case 'text':
      return {
        ...base,
        ...placement,
        kind,
        text: 'INCROYABLE',
        font_family: 'Inter Black',
        font_size: 96,
        text_color: '#FFFFFF',
        show_background: true,
        background_color: '#9146FF',
        background_opacity: 0.9,
      }
    case 'sticker':
      return { ...base, ...placement, kind, media_id: mediaId, width_ratio: 0.4 }
    case 'sound':
      return { ...base, kind, media_id: mediaId, volume: 1 }
    case 'speed':
      return { ...base, kind, factor: 0.5 }
  }
}

/** Times where one scene ends and the next one starts. */
export function sceneCutTimes(scenes: Scene[]): number[] {
  return scenes.slice(1).map((scene) => scene.start_seconds)
}

/**
 * One transition effect centred on each scene cut. Cuts that already have an effect of this
 * kind around them are skipped, so the action can be repeated safely.
 */
export function transitionsAtSceneCuts(
  kind: 'fade' | 'flash' | 'zap',
  scenes: Scene[],
  existing: Effect[],
  videoDuration: number,
  newId: () => string,
): Effect[] {
  const duration = describeEffect(kind).defaultDuration
  return sceneCutTimes(scenes)
    .filter(
      (cut) =>
        !existing.some((effect) => effect.kind === kind && effect.start_seconds <= cut && cut <= effectEnd(effect)),
    )
    // A fade is centred on the cut (dark at the cut); a flash or a zap starts with the new scene.
    .map((cut) => createEffect(kind, cut - (kind === 'fade' ? duration / 2 : 0), videoDuration, newId))
}

export function effectEnd(effect: Effect): number {
  return effect.start_seconds + effect.duration_seconds
}

export function isActiveAt(effect: Effect, timeSeconds: number): boolean {
  return effect.start_seconds <= timeSeconds && timeSeconds < effectEnd(effect)
}

export function sortEffects(effects: Effect[]): Effect[] {
  return [...effects].sort((first, second) => first.start_seconds - second.start_seconds)
}

/** Playback speed at a time of the source (slow motion / fast forward), 1 elsewhere. */
export function speedAt(effects: Effect[], timeSeconds: number): number {
  const active = sortEffects(effects).find((effect) => effect.kind === 'speed' && isActiveAt(effect, timeSeconds))
  return active?.kind === 'speed' ? active.factor : 1
}

/** Spreads overlapping effects on several rows of the timeline: effect id -> row (0, 1, ...). */
export function assignTimelineRows(effects: Effect[]): Map<string, number> {
  const rowEnds: number[] = []
  const rows = new Map<string, number>()
  for (const effect of sortEffects(effects)) {
    let row = rowEnds.findIndex((end) => end <= effect.start_seconds + 1e-6)
    if (row === -1) row = rowEnds.length
    rowEnds[row] = effectEnd(effect)
    rows.set(effect.id, row)
  }
  return rows
}
