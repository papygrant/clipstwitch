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

export interface Scene {
  id: string
  start_seconds: number
  end_seconds: number
  layout: SceneLayout
  cam_crop: NormalizedRect | null
  game_crop: NormalizedRect
}

export interface SubtitleCue {
  id: string
  start_seconds: number
  end_seconds: number
  text: string
}

export interface SubtitleStyle {
  enabled: boolean
  font_family: string
  font_size: number
  text_color: string
  outline_color: string
  outline_width: number
  uppercase: boolean
  vertical_offset: number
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

/** A title shown at the start of the video, faded out after a few seconds. */
export interface IntroText {
  enabled: boolean
  text: string
  duration_seconds: number
  fade_out_seconds: number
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
  subtitles: SubtitleCue[]
  subtitle_style: SubtitleStyle
  branding: BrandingStyle
  frame: FrameStyle
  intro_text: IntroText
}

export type ProjectEdit = Partial<
  Pick<
    Project,
    'name' | 'layout_id' | 'scenes' | 'subtitles' | 'subtitle_style' | 'branding' | 'frame' | 'intro_text'
  >
>

/** Where the cam and the game are taken from, as saved in a template. */
export interface CropPlacement {
  layout: SceneLayout
  cam_crop: NormalizedRect | null
  game_crop: NormalizedRect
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
  subtitle_style: SubtitleStyle | null
}

export type TemplatePartName = 'crop_placement' | 'branding' | 'frame' | 'intro_text' | 'subtitle_style'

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
  subtitle_center_y: number
}

export interface SafeZone {
  platform: string
  label: string
  top: number
  bottom: number
  left: number
  right: number
}

export type JobKind = 'import' | 'analysis' | 'transcription' | 'render'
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
