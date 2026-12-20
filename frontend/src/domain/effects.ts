// Editing rules for effects: what each kind is called, its defaults, and how to place them.
import type {
  ColorFilter,
  Effect,
  EffectKind,
  FadeMode,
  OverlayAnimation,
  Scene,
  TransitionStyle,
  ZoomEffect,
  ZoomTarget,
} from './types'

export type EffectFamily = 'image' | 'screen' | 'overlay' | 'sound' | 'time'

export interface EffectDescription {
  kind: EffectKind
  label: string
  icon: string
  family: EffectFamily
  hint: string
  defaultDuration: number
  /** Longest duration allowed (the backend refuses more). */
  maximumDuration?: number
  /** True when the duration is time added to the video (a pause) rather than a part of the clip. */
  addsTime?: boolean
}

/** Every effect kind, in the order shown in the editor. */
export const EFFECT_CATALOG: EffectDescription[] = [
  { kind: 'zap', label: 'Zap', icon: 'pi pi-bolt', family: 'screen', hint: 'Changement de chaîne télé', defaultDuration: 0.7 },
  { kind: 'zoom', label: 'Zoom', icon: 'pi pi-search-plus', family: 'image', hint: 'Zoom sur le jeu ou la cam', defaultDuration: 1.5 },
  { kind: 'shake', label: 'Tremblement', icon: 'pi pi-wave-pulse', family: 'image', hint: "L'image tremble", defaultDuration: 0.6 },
  { kind: 'flash', label: 'Flash', icon: 'pi pi-sun', family: 'screen', hint: 'Éclair de couleur', defaultDuration: 0.35 },
  { kind: 'fade', label: 'Fondu', icon: 'pi pi-circle-fill', family: 'screen', hint: 'Ouverture, fermeture ou passage au noir / au blanc', defaultDuration: 0.8 },
  { kind: 'transition', label: 'Transition de scène', icon: 'pi pi-arrow-right-arrow-left', family: 'screen', hint: 'Fondu enchaîné ou glissement, sur le changement de scène le plus proche', defaultDuration: 0.6 },
  { kind: 'color_filter', label: 'Filtre couleur', icon: 'pi pi-palette', family: 'image', hint: 'Noir et blanc, vintage…', defaultDuration: 3 },
  { kind: 'text', label: 'Texte animé', icon: 'pi pi-pencil', family: 'overlay', hint: 'Un mot qui apparaît', defaultDuration: 2 },
  { kind: 'sticker', label: 'Sticker', icon: 'pi pi-image', family: 'overlay', hint: 'Ton image par-dessus', defaultDuration: 2 },
  { kind: 'sound', label: 'Son', icon: 'pi pi-volume-up', family: 'sound', hint: 'Ton bruitage', defaultDuration: 1 },
  { kind: 'speed', label: 'Ralenti / accéléré', icon: 'pi pi-clock', family: 'time', hint: 'Change la vitesse', defaultDuration: 2 },
  { kind: 'freeze', label: 'Arrêt sur image', icon: 'pi pi-pause-circle', family: 'time', hint: "L'image se fige avec un zoom, puis repart", defaultDuration: 1.2, maximumDuration: 10, addsTime: true },
  { kind: 'dramatic', label: 'Moment dramatique', icon: 'pi pi-exclamation-circle', family: 'time', hint: 'Ralenti + noir et blanc + zoom', defaultDuration: 2 },
  { kind: 'replay', label: 'Instant replay', icon: 'pi pi-history', family: 'time', hint: 'Retour en arrière rapide, puis le passage rejoue', defaultDuration: 2, maximumDuration: 8 },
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

export const FADE_MODE_LABELS: Record<FadeMode, string> = {
  fade_in: 'Ouverture',
  dip: 'Passage',
  fade_out: 'Fermeture',
}

export const TRANSITION_STYLE_LABELS: Record<TransitionStyle, string> = {
  crossfade: 'Fondu enchaîné',
  slide_left: 'Glisse à gauche',
  slide_right: 'Glisse à droite',
  slide_up: 'Glisse en haut',
  slide_down: 'Glisse en bas',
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
      return { ...base, kind, color: '#000000', mode: 'dip' }
    case 'transition':
      return { ...base, kind, style: 'crossfade' }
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
    case 'freeze':
      // Time added to the video: not limited by the end of the clip.
      return {
        ...base,
        duration_seconds: description.defaultDuration,
        kind,
        zoom_factor: 1.4,
        target: 'whole',
        center_x: 0.5,
        center_y: 0.5,
      }
    case 'dramatic':
      return { ...base, kind, speed_factor: 0.5, zoom_factor: 1.3, target: 'whole', color_filter: 'black_and_white' }
    case 'replay':
      return { ...base, kind, replay_speed: 0.5, show_rewind: true, show_label: true }
  }
}

/**
 * Effects made of other effects replaced by them, like the export does
 * (backend/clipstwitch/domain/effects.py, expand_effects): a dramatic moment is a slow zoom,
 * a colour filter and slow motion over the same time.
 */
export function expandEffects(effects: Effect[]): Effect[] {
  return effects.flatMap((effect): Effect[] => {
    if (effect.kind !== 'dramatic') return [effect]
    const timing = { start_seconds: effect.start_seconds, duration_seconds: effect.duration_seconds }
    const parts: Effect[] = []
    if (effect.zoom_factor > 1) {
      const zoom: ZoomEffect = {
        ...timing,
        id: `${effect.id}-zoom`,
        kind: 'zoom',
        zoom_factor: Math.max(effect.zoom_factor, 1.05),
        target: effect.target,
        center_x: 0.5,
        center_y: 0.5,
        motion: 'progressive',
      }
      parts.push(zoom)
    }
    parts.push({ ...timing, id: `${effect.id}-color`, kind: 'color_filter', color_filter: effect.color_filter })
    if (effect.speed_factor < 1) parts.push({ ...timing, id: `${effect.id}-speed`, kind: 'speed', factor: effect.speed_factor })
    return parts
  })
}

/** Times where one scene ends and the next one starts. */
export function sceneCutTimes(scenes: Scene[]): number[] {
  return scenes.slice(1).map((scene) => scene.start_seconds)
}

/** The scene cut closest to `timeSeconds`, or null when the clip has a single scene. */
export function nearestSceneCut(scenes: Scene[], timeSeconds: number): number | null {
  const cuts = sceneCutTimes(scenes)
  if (cuts.length === 0) return null
  return cuts.reduce((best, cut) => (Math.abs(cut - timeSeconds) < Math.abs(best - timeSeconds) ? cut : best))
}

/** The transitions that can be put on every scene cut at once, and the effect each one makes. */
export const SCENE_CUT_TRANSITIONS = {
  crossfade: { label: 'Fondu enchaîné', kind: 'transition', centred: true, settings: { style: 'crossfade' } },
  slide: { label: 'Glissement', kind: 'transition', centred: true, settings: { style: 'slide_left' } },
  fade_black: { label: 'Fondu au noir', kind: 'fade', centred: true, settings: { color: '#000000', mode: 'dip' } },
  fade_white: { label: 'Fondu au blanc', kind: 'fade', centred: true, settings: { color: '#FFFFFF', mode: 'dip' } },
  flash: { label: 'Flash', kind: 'flash', centred: false, settings: {} },
  zap: { label: 'Zap', kind: 'zap', centred: false, settings: {} },
} as const satisfies Record<string, { label: string; kind: EffectKind; centred: boolean; settings: object }>

export type SceneCutTransition = keyof typeof SCENE_CUT_TRANSITIONS

/**
 * One transition on each scene cut. Cuts that already have an effect of the same kind around
 * them are skipped, so the action can be repeated safely.
 */
export function transitionsAtSceneCuts(
  choice: SceneCutTransition,
  scenes: Scene[],
  existing: Effect[],
  videoDuration: number,
  newId: () => string,
): Effect[] {
  const { kind, centred, settings } = SCENE_CUT_TRANSITIONS[choice]
  const duration = describeEffect(kind).defaultDuration
  return sceneCutTimes(scenes)
    .filter(
      (cut) =>
        !existing.some((effect) => effect.kind === kind && effect.start_seconds <= cut && cut <= effectEnd(effect)),
    )
    // A fade or a transition is centred on the cut; a flash or a zap starts with the new scene.
    .map((cut) => ({ ...createEffect(kind, cut - (centred ? duration / 2 : 0), videoDuration, newId), ...settings }) as Effect)
}

/** How much of the clip an effect covers: none for a freeze frame, whose duration is a pause. */
export function sourceSpan(effect: Effect): number {
  return describeEffect(effect.kind).addsTime ? 0 : effect.duration_seconds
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

/** Playback speed at a time of the source (slow motion / fast forward), 1 elsewhere.
 * `effects` must be expanded (see expandEffects): a dramatic moment slows the video down too. */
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
