// Draws an approximation of the exported frame on a canvas, from the playing source video.
// The geometry is the same as the FFmpeg export (backend/clipstwitch/rendering/filter_graph.py).
import { EXTRA_CAPTURE_BORDER_PX, extraCapturePlacement } from '@/domain/extraCaptures'
import { FULL_FRAME, fitAspectRatio } from '@/domain/geometry'
import { endScreenOpacity, introOpacity } from '@/domain/textCards'
import type { TrimBounds } from '@/domain/trim'
import { drawContentEffects } from './effects/contentEffects'
import { drawOverlayEffects, type OverlayEffectImages } from './effects/overlayEffects'
import { ScratchCanvas } from './effects/scratchCanvas'
import { drawScreenEffects } from './effects/screenEffects'
import type {
  CanvasSlot,
  Effect,
  EndScreen,
  ExtraCapture,
  IntroText,
  NormalizedRect,
  Scene,
  VerticalLayout,
} from '@/domain/types'

export interface FrameContent {
  video: HTMLVideoElement
  scene: Scene | undefined
  layout: VerticalLayout
  /** Banner + frame, full canvas size, rendered by the backend like in the export. */
  overlay: HTMLImageElement | null
  /** Intro text and end screen images (full canvas), rendered by the backend like in the export. */
  introImage: HTMLImageElement | null
  introText: IntroText
  endScreenImage: HTMLImageElement | null
  endScreen: EndScreen
  /** The exported part of the source: the intro and the end screen are placed against it. */
  trim: TrimBounds
  timeSeconds: number
  effects: Effect[]
  effectImages: OverlayEffectImages
}

// The blurred background is drawn at a quarter of the size, like in the export: blurring the
// full canvas on every frame would make the whole interface stutter.
const BACKGROUND_DOWNSCALE = 4
const BACKGROUND_FILTER = 'blur(7px) brightness(0.8)'

export class VerticalFrameRenderer {
  private readonly scratch = new ScratchCanvas()
  private readonly background = document.createElement('canvas')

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
    for (const capture of scene?.extra_captures ?? []) this.drawExtraCapture(video, capture, layout)
    const { effects, timeSeconds } = content
    drawContentEffects(context, this.scratch, effects, layout, timeSeconds)
    if (content.overlay?.complete && content.overlay.naturalWidth) {
      context.drawImage(content.overlay, 0, 0, layout.canvas_width, layout.canvas_height)
    }
    this.drawTextCard(content.introImage, introOpacity(content.introText, content.trim, timeSeconds), layout)
    this.drawTextCard(
      content.endScreenImage,
      endScreenOpacity(content.endScreen, content.trim, timeSeconds),
      layout,
    )
    drawScreenEffects(context, this.scratch, effects, layout, timeSeconds)
    drawOverlayEffects(context, effects, content.effectImages, layout, timeSeconds)
  }

  private drawBackground(video: HTMLVideoElement, layout: VerticalLayout, sourceAspectRatio: number): void {
    const width = Math.round(layout.canvas_width / BACKGROUND_DOWNSCALE)
    const height = Math.round(layout.canvas_height / BACKGROUND_DOWNSCALE)
    if (this.background.width !== width || this.background.height !== height) {
      this.background.width = width
      this.background.height = height
    }
    const small = this.background.getContext('2d')!
    const crop = fitAspectRatio(FULL_FRAME, layout.canvas_width / layout.canvas_height, sourceAspectRatio)
    small.filter = BACKGROUND_FILTER
    small.drawImage(
      video,
      crop.x * video.videoWidth,
      crop.y * video.videoHeight,
      crop.width * video.videoWidth,
      crop.height * video.videoHeight,
      0,
      0,
      width,
      height,
    )
    this.context.drawImage(this.background, 0, 0, layout.canvas_width, layout.canvas_height)
  }

  /** Same placement as the export: the crop keeps its proportions, with an optional border. */
  private drawExtraCapture(video: HTMLVideoElement, capture: ExtraCapture, layout: VerticalLayout): void {
    const placement = extraCapturePlacement(capture, { width: video.videoWidth, height: video.videoHeight }, layout)
    if (capture.show_border) {
      const border = EXTRA_CAPTURE_BORDER_PX
      this.context.fillStyle = capture.border_color
      this.context.fillRect(
        placement.x - border,
        placement.y - border,
        placement.width + 2 * border,
        placement.height + 2 * border,
      )
    }
    const crop = capture.source_crop
    this.context.drawImage(
      video,
      crop.x * video.videoWidth,
      crop.y * video.videoHeight,
      crop.width * video.videoWidth,
      crop.height * video.videoHeight,
      placement.x,
      placement.y,
      placement.width,
      placement.height,
    )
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

  private drawTextCard(image: HTMLImageElement | null, opacity: number, layout: VerticalLayout): void {
    if (opacity <= 0 || !image?.complete || !image.naturalWidth) return
    this.context.save()
    this.context.globalAlpha = opacity
    this.context.drawImage(image, 0, 0, layout.canvas_width, layout.canvas_height)
    this.context.restore()
  }
}
