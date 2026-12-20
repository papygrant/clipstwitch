// Draws an approximation of the exported frame on a canvas, from the playing source video.
// The geometry is the same as the FFmpeg export (backend/clipstwitch/rendering/filter_graph.py).
import { FULL_FRAME, fitAspectRatio } from '@/domain/geometry'
import { drawContentEffects } from './effects/contentEffects'
import { drawOverlayEffects, type OverlayEffectImages } from './effects/overlayEffects'
import { ScratchCanvas } from './effects/scratchCanvas'
import { drawScreenEffects } from './effects/screenEffects'
import type {
  CanvasSlot,
  Effect,
  IntroText,
  NormalizedRect,
  Scene,
  SubtitleCue,
  SubtitleStyle,
  VerticalLayout,
} from '@/domain/types'

export interface FrameContent {
  video: HTMLVideoElement
  scene: Scene | undefined
  layout: VerticalLayout
  /** Banner + frame, full canvas size, rendered by the backend like in the export. */
  overlay: HTMLImageElement | null
  /** Intro text image (full canvas), shown at the start of the video. */
  introImage: HTMLImageElement | null
  introText: IntroText
  timeSeconds: number
  activeCue: SubtitleCue | undefined
  subtitleStyle: SubtitleStyle
  effects: Effect[]
  effectImages: OverlayEffectImages
}

const BACKGROUND_FILTER = 'blur(28px) brightness(0.8)'

export class VerticalFrameRenderer {
  private readonly scratch = new ScratchCanvas()

  constructor(private readonly context: CanvasRenderingContext2D) {}

  draw(content: FrameContent): void {
    const { video, scene, layout } = content
    const context = this.context
    context.fillStyle = '#000'
    context.fillRect(0, 0, layout.canvas_width, layout.canvas_height)
    if (video.readyState < 2 || !video.videoWidth) return

    const sourceAspectRatio = video.videoWidth / video.videoHeight
    this.drawBackground(video, layout, sourceAspectRatio)
    if (scene?.layout === 'split' && scene.cam_crop) {
      this.drawCrop(video, scene.cam_crop, layout.cam_slot, sourceAspectRatio)
      this.drawCrop(video, scene.game_crop, layout.game_slot, sourceAspectRatio)
    } else if (scene) {
      this.drawCrop(video, scene.game_crop, layout.single_slot, sourceAspectRatio)
    }
    const { effects, timeSeconds } = content
    drawContentEffects(context, this.scratch, effects, layout, timeSeconds)
    if (content.overlay?.complete && content.overlay.naturalWidth) {
      context.drawImage(content.overlay, 0, 0, layout.canvas_width, layout.canvas_height)
    }
    this.drawIntroText(content)
    if (content.activeCue && content.subtitleStyle.enabled) {
      this.drawSubtitle(content.activeCue, content.subtitleStyle, layout)
    }
    drawScreenEffects(context, this.scratch, effects, layout, timeSeconds)
    drawOverlayEffects(context, effects, content.effectImages, layout, timeSeconds)
  }

  private drawBackground(video: HTMLVideoElement, layout: VerticalLayout, sourceAspectRatio: number): void {
    const crop = fitAspectRatio(FULL_FRAME, layout.canvas_width / layout.canvas_height, sourceAspectRatio)
    this.context.save()
    this.context.filter = BACKGROUND_FILTER
    const fullCanvas = { x: 0, y: 0, width: layout.canvas_width, height: layout.canvas_height }
    this.drawCrop(video, crop, fullCanvas, sourceAspectRatio)
    this.context.restore()
  }

  private drawCrop(video: HTMLVideoElement, crop: NormalizedRect, slot: CanvasSlot, sourceAspectRatio: number): void {
    const fitted = fitAspectRatio(crop, slot.width / slot.height, sourceAspectRatio)
    this.context.drawImage(
      video,
      fitted.x * video.videoWidth,
      fitted.y * video.videoHeight,
      fitted.width * video.videoWidth,
      fitted.height * video.videoHeight,
      slot.x,
      slot.y,
      slot.width,
      slot.height,
    )
  }

  /** Same timing as the export: fully visible, then faded out at the end of its duration. */
  private drawIntroText({ introImage, introText, timeSeconds, layout }: FrameContent): void {
    if (!introText.enabled || !introImage?.complete || !introImage.naturalWidth) return
    if (timeSeconds > introText.duration_seconds) return
    const fadeStart = introText.duration_seconds - introText.fade_out_seconds
    const opacity =
      timeSeconds <= fadeStart ? 1 : (introText.duration_seconds - timeSeconds) / introText.fade_out_seconds
    this.context.save()
    this.context.globalAlpha = Math.max(opacity, 0)
    this.context.drawImage(introImage, 0, 0, layout.canvas_width, layout.canvas_height)
    this.context.restore()
  }

  private drawSubtitle(cue: SubtitleCue, style: SubtitleStyle, layout: VerticalLayout): void {
    const context = this.context
    const text = style.uppercase ? cue.text.toUpperCase() : cue.text
    const fontWeight = style.font_family.includes('Black') ? 900 : style.font_family.includes('Extra') ? 800 : 600
    context.save()
    context.font = `${fontWeight} ${style.font_size}px Inter`
    context.textAlign = 'center'
    context.textBaseline = 'middle'
    context.lineJoin = 'round'
    const x = layout.canvas_width / 2
    const y = layout.subtitle_center_y + style.vertical_offset
    if (style.outline_width > 0) {
      context.strokeStyle = style.outline_color
      context.lineWidth = style.outline_width * 2
      context.strokeText(text, x, y, layout.canvas_width - 120)
    }
    context.fillStyle = style.text_color
    context.fillText(text, x, y, layout.canvas_width - 120)
    context.restore()
  }
}
