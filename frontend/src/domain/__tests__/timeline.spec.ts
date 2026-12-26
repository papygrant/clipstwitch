import { describe, expect, it } from 'vitest'
import { changeSceneLayout, findSceneIndexAt, removeScene, splitSceneAt } from '../timeline'
import type { Scene, SourceVideo, VerticalLayout } from '../types'

const crop = { x: 0, y: 0, width: 1, height: 1 }
const scene = (id: string, start: number, end: number): Scene => ({
  id,
  start_seconds: start,
  end_seconds: end,
  layout: 'single',
  cam_crop: null,
  extra_captures: [],
  cam_alignment: { x: 0.5, y: 0.5 },
  game_alignment: { x: 0.5, y: 0.5 },
  game_crop: crop,
})

const SOURCE: SourceVideo = { filename: 'c.mp4', duration_seconds: 10, width: 1920, height: 1080, frame_rate: 30, has_audio: true }
const LAYOUT: VerticalLayout = {
  id: 'classic',
  label: '',
  canvas_width: 1080,
  canvas_height: 1920,
  cam_slot: { x: 0, y: 0, width: 1080, height: 660 },
  banner_slot: { x: 0, y: 660, width: 1080, height: 130 },
  game_slot: { x: 0, y: 790, width: 1080, height: 1130 },
  single_slot: { x: 0, y: 0, width: 1080, height: 1920 },
}

describe('timeline editing', () => {
  it('finds the scene under the playhead', () => {
    expect(findSceneIndexAt([scene('a', 0, 4), scene('b', 4, 10)], 5)).toBe(1)
  })

  it('splits a scene in two halves that keep its framing', () => {
    const scenes = splitSceneAt([scene('a', 0, 10)], 4, () => 'b')

    expect(scenes.map((item) => [item.id, item.start_seconds, item.end_seconds])).toEqual([
      ['a', 0, 4],
      ['b', 4, 10],
    ])
    expect(scenes[1]!.game_crop).toEqual(crop)
  })

  it('gives the time of a removed scene to its neighbour', () => {
    const scenes = removeScene([scene('a', 0, 4), scene('b', 4, 7), scene('c', 7, 10)], 'b')

    expect(scenes.map((item) => [item.id, item.start_seconds, item.end_seconds])).toEqual([
      ['a', 0, 7],
      ['c', 7, 10],
    ])
  })

  it('adds a cam crop when switching to cam + game', () => {
    const changed = changeSceneLayout(scene('a', 0, 10), 'split', SOURCE, LAYOUT)

    expect(changed.layout).toBe('split')
    expect(changed.cam_crop).not.toBeNull()
  })
})
