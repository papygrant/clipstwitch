// Where an extra capture lands on the vertical video.
// Mirrors backend/clipstwitch/domain/extra_captures.py: keep both in sync.
import type { CanvasSlot, ExtraCapture, NormalizedRect, SourceVideo, VerticalLayout } from './types'

/** Thickness of the optional coloured border, in output pixels. */
export const EXTRA_CAPTURE_BORDER_PX = 6
export const DEFAULT_EXTRA_CAPTURE_CROP: NormalizedRect = { x: 0.35, y: 0.35, width: 0.3, height: 0.3 }

export function newExtraCapture(id: string): ExtraCapture {
  return {
    id,
    source_crop: { ...DEFAULT_EXTRA_CAPTURE_CROP },
    center_x: 0.5,
    center_y: 0.5,
    width: 0.45,
    show_border: true,
    border_color: '#9146FF',
  }
}

/** Its width is chosen, its height keeps the crop's proportions, and it stays inside the video. */
export function extraCapturePlacement(
  capture: ExtraCapture,
  source: Pick<SourceVideo, 'width' | 'height'>,
  layout: VerticalLayout,
): CanvasSlot {
  const crop = capture.source_crop
  const cropAspectRatio = (crop.width * source.width) / Math.max(crop.height * source.height, 1e-6)
  const width = even(Math.min(capture.width * layout.canvas_width, layout.canvas_height * cropAspectRatio))
  const height = even(width / cropAspectRatio)
  const x = Math.round(capture.center_x * layout.canvas_width - width / 2)
  const y = Math.round(capture.center_y * layout.canvas_height - height / 2)
  return {
    x: Math.min(Math.max(x, 0), layout.canvas_width - width),
    y: Math.min(Math.max(y, 0), layout.canvas_height - height),
    width,
    height,
  }
}

/** FFmpeg's YUV 4:2:0 needs even sizes (same rounding as the export). */
function even(value: number): number {
  return Math.max(2, Math.round(value / 2) * 2)
}
