// The exported part of the clip. Mirrors ClipTrim.bounds (backend/clipstwitch/domain/project.py).
import type { ClipTrim } from './types'

export const MINIMUM_CLIP_SECONDS = 0.5

export interface TrimBounds {
  start: number
  end: number
}

/** Start and end, kept inside the video and at least ``MINIMUM_CLIP_SECONDS`` apart. */
export function trimBounds(trim: ClipTrim, durationSeconds: number): TrimBounds {
  const end = Math.min(trim.end_seconds ?? durationSeconds, durationSeconds)
  const start = Math.min(trim.start_seconds, Math.max(end - MINIMUM_CLIP_SECONDS, 0))
  return { start, end }
}

/** Move the start of the clip, never past its end. */
export function withTrimStart(trim: ClipTrim, startSeconds: number, durationSeconds: number): ClipTrim {
  const { end } = trimBounds(trim, durationSeconds)
  return { ...trim, start_seconds: roundToTenth(clampNumber(startSeconds, 0, end - MINIMUM_CLIP_SECONDS)) }
}

/** Move the end of the clip, never before its start. ``null`` when it is the end of the video. */
export function withTrimEnd(trim: ClipTrim, endSeconds: number, durationSeconds: number): ClipTrim {
  const end = roundToTenth(clampNumber(endSeconds, trim.start_seconds + MINIMUM_CLIP_SECONDS, durationSeconds))
  return { ...trim, end_seconds: end >= durationSeconds - 0.05 ? null : end }
}

function roundToTenth(seconds: number): number {
  return Math.round(seconds * 10) / 10
}

function clampNumber(value: number, minimum: number, maximum: number): number {
  return Math.min(Math.max(value, minimum), Math.max(minimum, maximum))
}
