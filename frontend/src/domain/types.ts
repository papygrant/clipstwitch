// Mirrors the backend models (backend/clipstwitch/domain). Keep both sides in sync.

/** Rectangle in fractions (0..1) of the source frame. */
export interface NormalizedRect {
  x: number
  y: number
  width: number
  height: number
}

/** Rectangle in pixels of the vertical canvas. */
export interface CanvasSlot {
  x: number
  y: number
  width: number
  height: number
}

export interface SourceVideo {
  filename: string
  duration_seconds: number
  width: number
  height: number
  frame_rate: number
  has_audio: boolean
}

export type SceneLayout = 'split' | 'single'

/** One more part of the source shown where the user wants; it keeps its crop's proportions. */
export interface ExtraCapture {
  id: string
  source_crop: NormalizedRect
  /** Center of the picture, in fractions (0..1) of the vertical video. */
  center_x: number
  center_y: number
  /** Width, in fractions of the vertical video's width. */
  width: number
  show_border: boolean
  border_color: string
}

/** Where a crop sits in its slot when its shape leaves room: 0 = left / top, 1 = right / bottom. */
export interface SlotAlignment {
  x: number
  y: number
}

export interface Scene {
  id: string
  start_seconds: number
  end_seconds: number
  layout: SceneLayout
  cam_crop: NormalizedRect | null
  game_crop: NormalizedRect
  cam_alignment: SlotAlignment
  game_alignment: SlotAlignment
  extra_captures: ExtraCapture[]
}

export interface BrandingStyle {
  enabled: boolean
  channel_name: string
  show_twitch_logo: boolean
  font_family: string
  background_color: string
  text_color: string
  border_color: string
}

export interface FrameStyle {
  enabled: boolean
  frame_id: string
}

/** A block of text drawn over the video for a few seconds. */
export interface TextCard {
  enabled: boolean
  text: string
  duration_seconds: number
  /** Center of the text box, in fractions (0..1) of the vertical video. */
  center_x: number
  center_y: number
  font_family: string
  font_size: number
  text_color: string
  show_background: boolean
  background_color: string
  background_opacity: number
}

export type TextCardName = 'intro' | 'end'

/** A title shown at the start of the video, faded out after a few seconds. */
export interface IntroText extends TextCard {
  fade_out_seconds: number
}

/** A call to action over the last seconds of the video, faded in. */
export interface EndScreen extends TextCard {
  fade_in_seconds: number
}

/** The exported part of the source. ``end_seconds = null``: up to the end. */
export interface ClipTrim {
  start_seconds: number
  end_seconds: number | null
}

export interface AudioSettings {
  normalize_loudness: boolean
  /** A sound of the media library looped under the clip. */
  music_media_id: string | null
  music_volume: number
  duck_music_under_voice: boolean
}

export interface FramePreset {
  id: string
  label: string
  filename: string
  /** Built-in frames cannot be deleted. */
  builtin: boolean
}

export interface ExportedVideo {
  id: string
  /** Absolute path of the vertical video on the computer. */
  path: string
  created_at: string
}

// --- effects (backend/clipstwitch/domain/effects.py) ---------------------------------------

interface TimedEffect {
  id: string
  start_seconds: number
  duration_seconds: number
}

export type ZoomMotion = 'punch' | 'progressive'
export type ZoomTarget = 'game' | 'cam' | 'whole'

export interface ZoomEffect extends TimedEffect {
  kind: 'zoom'
  zoom_factor: number
  target: ZoomTarget
  /** Point kept in place, in fractions (0..1) of the zoomed part. */
  center_x: number
  center_y: number
  motion: ZoomMotion
}

export interface FlashEffect extends TimedEffect {
  kind: 'flash'
  color: string
  intensity: number
}

export interface ShakeEffect extends TimedEffect {
  kind: 'shake'
  intensity: number
}

export type ColorFilter =
  | 'black_and_white'
  | 'vintage'
  | 'saturated'
  | 'warm'
  | 'cold'
  | 'contrast'
  | 'negative'

export interface ColorFilterEffect extends TimedEffect {
  kind: 'color_filter'
  color_filter: ColorFilter
}

/** dip: to the colour and back; fade_in: from the colour (opening); fade_out: to the colour. */
export type FadeMode = 'dip' | 'fade_in' | 'fade_out'

export interface FadeEffect extends TimedEffect {
  kind: 'fade'
  color: string
  mode: FadeMode
}

export interface ZapEffect extends TimedEffect {
  kind: 'zap'
}

export type TransitionStyle = 'crossfade' | 'slide_left' | 'slide_right' | 'slide_up' | 'slide_down'

/** Passage between two scenes, on the scene cut closest to its middle (see sceneTransitions.ts). */
export interface SceneTransitionEffect extends TimedEffect {
  kind: 'transition'
  style: TransitionStyle
}

export type OverlayAnimation = 'pop' | 'slide' | 'fade'

interface OverlayPlacement {
  center_x: number
  center_y: number
  animation: OverlayAnimation
}

export interface TextEffect extends TimedEffect, OverlayPlacement {
  kind: 'text'
  text: string
  font_family: string
  font_size: number
  text_color: string
  show_background: boolean
  background_color: string
  background_opacity: number
}

export interface StickerEffect extends TimedEffect, OverlayPlacement {
  kind: 'sticker'
  media_id: string
  /** Width as a fraction of the vertical video's width. */
  width_ratio: number
}

export interface SoundEffect extends TimedEffect {
  kind: 'sound'
  media_id: string
  volume: number
}

export interface SpeedEffect extends TimedEffect {
  kind: 'speed'
  factor: number
}

/** The picture stops at its start for its duration (time added to the video), with a slow zoom. */
export interface FreezeFrameEffect extends TimedEffect {
  kind: 'freeze'
  /** 1: no zoom. */
  zoom_factor: number
  target: ZoomTarget
  center_x: number
  center_y: number
}

/** Slow motion + colour filter + slow zoom (see expandEffects). */
export interface DramaticEffect extends TimedEffect {
  kind: 'dramatic'
  speed_factor: number
  zoom_factor: number
  target: ZoomTarget
  color_filter: ColorFilter
}

/** Once the moment has played: a quick rewind, then the moment again. */
export interface InstantReplayEffect extends TimedEffect {
  kind: 'replay'
  replay_speed: number
  show_rewind: boolean
  show_label: boolean
}

export type Effect =
  | ZoomEffect
  | FlashEffect
  | ShakeEffect
  | ColorFilterEffect
  | FadeEffect
  | ZapEffect
  | SceneTransitionEffect
  | TextEffect
  | StickerEffect
  | SoundEffect
  | SpeedEffect
  | FreezeFrameEffect
  | DramaticEffect
  | InstantReplayEffect

export type EffectKind = Effect['kind']

export type MediaKind = 'image' | 'sound'

export interface MediaAsset {
  id: string
  label: string
  kind: MediaKind
  filename: string
  width: number | null
  height: number | null
  duration_seconds: number | null
}

export interface Project {
  id: string
  name: string
  created_at: string
  updated_at: string
  source: SourceVideo
  /** Absolute path of the horizontal video on the computer. */
  source_path: string
  exports: ExportedVideo[]
  layout_id: string
  scenes: Scene[]
  branding: BrandingStyle
  frame: FrameStyle
  intro_text: IntroText
  end_screen: EndScreen
  effects: Effect[]
  trim: ClipTrim
  audio: AudioSettings
}

export type ProjectEdit = Partial<
  Pick<
    Project,
    | 'name'
    | 'layout_id'
    | 'scenes'
    | 'branding'
    | 'frame'
    | 'intro_text'
    | 'end_screen'
    | 'effects'
    | 'trim'
    | 'audio'
  >
>

/** Where the cam and the game are taken from, as saved in a template. */
export interface CropPlacement {
  layout: SceneLayout
  cam_crop: NormalizedRect | null
  game_crop: NormalizedRect
  cam_alignment: SlotAlignment
  game_alignment: SlotAlignment
  extra_captures: ExtraCapture[]
}

/** A saved set of settings reused on later clips. A part set to null was not saved. */
export interface LayoutTemplate {
  id: string
  name: string
  created_at: string
  layout_id: string
  crop_placement: CropPlacement | null
  branding: BrandingStyle | null
  frame: FrameStyle | null
  intro_text: IntroText | null
  end_screen: EndScreen | null
  audio: AudioSettings | null
}

export type TemplatePartName = 'crop_placement' | 'branding' | 'frame' | 'intro_text' | 'end_screen' | 'audio'

export type TemplateParts = Record<TemplatePartName, boolean>

export interface VerticalLayout {
  id: string
  label: string
  canvas_width: number
  canvas_height: number
  cam_slot: CanvasSlot
  banner_slot: CanvasSlot
  game_slot: CanvasSlot
  single_slot: CanvasSlot
}

export interface SafeZone {
  platform: string
  label: string
  top: number
  bottom: number
  left: number
  right: number
}

export type JobKind = 'import' | 'analysis' | 'render'
export type JobStatus = 'queued' | 'running' | 'succeeded' | 'failed'

export interface Job {
  id: string
  project_id: string | null
  kind: JobKind
  status: JobStatus
  progress: number
  message: string
  error: string | null
  result: Record<string, unknown> | null
}

export interface StoragePreferences {
  /** Folder where imported horizontal clips are saved. */
  sources_dir: string
  /** Folder where exported vertical videos are saved. */
  exports_dir: string
}
