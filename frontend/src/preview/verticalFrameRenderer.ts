// Draws an approximation of the exported frame on a canvas, from the playing source video.
// The geometry is the same as the FFmpeg export (backend/clipstwitch/rendering/filter_graph.py).
import { EXTRA_CAPTURE_BORDER_PX, extraCapturePlacement } from '@/domain/extraCaptures'
import { FULL_FRAME, fitAspectRatio } from '@/domain/geometry'
import type { ActiveSceneTransition } from '@/domain/sceneTransitions'
import { fillsSlot, placedParts } from '@/domain/slotPlacement'
import { endScreenOpacity, introOpacity } from '@/domain/textCards'
import { REPLAY_LABEL_CENTER_Y, freezeZoom, showsReplayLabel, type ActiveTimeEffect } from '@/domain/timeEffects'
import type { TrimBounds } from '@/domain/trim'
import { drawContentEffects, drawZoom } from './effects/contentEffects'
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
  /** Expanded effects (see expandEffects). */
  effects: Effect[]
  effectImages: OverlayEffectImages
  /** Crossfade or slide between two scenes, played instead of `scene`. */
  sceneTransition: ActiveSceneTransition | null
  /** Freeze frame or instant replay being played. */
  timeEffect: ActiveTimeEffect | null
}

/** Direction each scene moves in during a slide (the next scene comes from the other side). */
const SLIDE_DIRECTIONS = {
  slide_left: { x: -1, y: 0 },
  slide_right: { x: 1, y: 0 },
  slide_up: { x: 0, y: -1 },
  slide_down: { x: 0, y: 1 },
} as const

// The blurred background is drawn at a quarter of the size, like in the export: blurring the
// full canvas on every frame would make the whole interface stutter.
const BACKGROUND_DOWNSCALE = 4
const BACKGROUND_FILTER = 'blur(7px) brightness(0.8)'

export class VerticalFrameRenderer {
  private readonly scratch = new ScratchCanvas()
  private readonly background = document.createElement('canvas')
  // The two scenes of a transition are drawn apart, then mixed.
  private readonly outgoingScene = document.createElement('canvas')
  private readonly incomingScene = document.createElement('canvas')

  constructor(private readonly context: CanvasRenderingContext2D) {}

  draw(content: FrameContent): void {
    const { video, scene, layout } = content
    const context = this.context
    // While the video seeks (a rewind seeks at every frame), the last picture stays on screen.
    if (video.readyState < 2 || !video.videoWidth) return
    context.fillStyle = '#000'
    context.fillRect(0, 0, layout.canvas_width, layout.canvas_height)

    if (content.sceneTransition) this.drawSceneTransition(video, content.sceneTransition, layout)
    else this.drawScene(context, video, scene, layout)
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
    this.drawTimeEffect(content)
  }

  /** The scene's parts (blurred background, cam, game, extra captures) on `target`. */
  private drawScene(
    target: CanvasRenderingContext2D,
    video: HTMLVideoElement,
    scene: Scene | undefined,
    layout: VerticalLayout,
  ): void {
    const sourceAspectRatio = video.videoWidth / video.videoHeight
    this.drawBackground(target, video, layout, sourceAspectRatio)
    const source = { width: video.videoWidth, height: video.videoHeight }
    for (const part of scene ? placedParts(scene, layout, source) : []) {
      // Same as the export: the crop keeps its shape, the rest of its slot is black.
      if (!fillsSlot(part.placement, part.slot)) {
        target.fillStyle = '#000'
        target.fillRect(part.slot.x, part.slot.y, part.slot.width, part.slot.height)
      }
      this.drawCrop(target, video, part.crop, part.placement)
    }
    for (const capture of scene?.extra_captures ?? []) this.drawExtraCapture(target, video, capture, layout)
  }

  /** Same as the export's xfade: both scenes show the same moment of the source. */
  private drawSceneTransition(video: HTMLVideoElement, transition: ActiveSceneTransition, layout: VerticalLayout): void {
    const { canvas_width: width, canvas_height: height } = layout
    const outgoing = this.sceneCanvas(this.outgoingScene, layout)
    const incoming = this.sceneCanvas(this.incomingScene, layout)
    this.drawScene(outgoing.getContext('2d')!, video, transition.from, layout)
    this.drawScene(incoming.getContext('2d')!, video, transition.to, layout)
    const { progress } = transition
    const context = this.context
    if (transition.style === 'crossfade') {
      context.drawImage(outgoing, 0, 0)
      context.save()
      context.globalAlpha = progress
      context.drawImage(incoming, 0, 0)
      context.restore()
      return
    }
    // Slide: the outgoing scene leaves in the direction, pushed by the incoming one.
    const direction = SLIDE_DIRECTIONS[transition.style]
    const outgoingX = direction.x * progress * width
    const outgoingY = direction.y * progress * height
    context.drawImage(outgoing, outgoingX, outgoingY)
    context.drawImage(incoming, outgoingX - direction.x * width, outgoingY - direction.y * height)
  }

  private sceneCanvas(canvas: HTMLCanvasElement, layout: VerticalLayout): HTMLCanvasElement {
    if (canvas.width !== layout.canvas_width || canvas.height !== layout.canvas_height) {
      canvas.width = layout.canvas_width
      canvas.height = layout.canvas_height
    }
    return canvas
  }

  /** Freeze frame zoom and "REPLAY" label, drawn over everything like in the export. */
  private drawTimeEffect(content: FrameContent): void {
    const active = content.timeEffect
    if (active?.phase === 'freeze') {
      const zoom = freezeZoom(active.effect)
      if (zoom) drawZoom(this.context, this.scratch, zoom, content.layout, active.progress * zoom.duration_seconds)
    } else if (showsReplayLabel(active)) {
      const label = content.effectImages.get(active.effect.id)
      if (!label?.image.complete || !label.image.naturalWidth) return
      const x = (content.layout.canvas_width - label.width) / 2
      const y = content.layout.canvas_height * REPLAY_LABEL_CENTER_Y - label.height / 2
      this.context.drawImage(label.image, x, y, label.width, label.height)
    }
  }

  private drawBackground(
    target: CanvasRenderingContext2D,
    video: HTMLVideoElement,
    layout: VerticalLayout,
    sourceAspectRatio: number,
  ): void {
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
    target.drawImage(this.background, 0, 0, layout.canvas_width, layout.canvas_height)
  }

  /** Same placement as the export: the crop keeps its proportions, with an optional border. */
  private drawExtraCapture(
    target: CanvasRenderingContext2D,
    video: HTMLVideoElement,
    capture: ExtraCapture,
    layout: VerticalLayout,
  ): void {
    const placement = extraCapturePlacement(capture, { width: video.videoWidth, height: video.videoHeight }, layout)
    if (capture.show_border) {
      const border = EXTRA_CAPTURE_BORDER_PX
      target.fillStyle = capture.border_color
      target.fillRect(
        placement.x - border,
        placement.y - border,
        placement.width + 2 * border,
        placement.height + 2 * border,
      )
    }
    const crop = capture.source_crop
    target.drawImage(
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

  private drawCrop(target: CanvasRenderingContext2D, video: HTMLVideoElement, crop: NormalizedRect, slot: CanvasSlot): void {
    target.drawImage(
      video,
      crop.x * video.videoWidth,
      crop.y * video.videoHeight,
      crop.width * video.videoWidth,
      crop.height * video.videoHeight,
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
