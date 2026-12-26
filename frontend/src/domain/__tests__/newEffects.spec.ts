import { describe, expect, it } from 'vitest'
import { createEffect, expandEffects, nearestSceneCut, speedAt, transitionsAtSceneCuts } from '../effects'
import { fadeWeightAt } from '../effectCurves'
import { sceneTransitionAt, sceneTransitions } from '../sceneTransitions'
import { freezeZoom, timeEffectReached } from '../timeEffects'
import type { Effect, FreezeFrameEffect, Scene, SceneTransitionEffect } from '../types'

let counter = 0
const newId = () => `id${counter++}`
const scene = (start: number, end: number): Scene => ({
  id: newId(),
  start_seconds: start,
  end_seconds: end,
  layout: 'single',
  cam_crop: null,
  extra_captures: [],
  cam_alignment: { x: 0.5, y: 0.5 },
  game_alignment: { x: 0.5, y: 0.5 },
  game_crop: { x: 0, y: 0, width: 1, height: 1 },
})
const transition = (start: number, duration: number): SceneTransitionEffect => ({
  ...(createEffect('transition', start, 10, newId) as SceneTransitionEffect),
  duration_seconds: duration,
})

describe('fades (same curves as the export)', () => {
  it('opens from the colour, closes to it, or dips through it', () => {
    expect(fadeWeightAt('fade_in', 2, 0)).toBe(1)
    expect(fadeWeightAt('fade_in', 2, 2)).toBe(0)
    expect(fadeWeightAt('fade_out', 2, 0)).toBe(0)
    expect(fadeWeightAt('fade_out', 2, 2)).toBe(1)
    expect(fadeWeightAt('dip', 2, 1)).toBe(1)
  })
})

describe('scene transitions', () => {
  const scenes = [scene(0, 4), scene(4, 4.5), scene(4.5, 10)]

  it('goes on the closest cut and never lasts longer than a scene', () => {
    const transitions = sceneTransitions([transition(3.6, 0.8), transition(7, 1)], scenes)
    expect([...transitions.keys()]).toEqual([0])
    expect(transitions.get(0)!.durationSeconds).toBeCloseTo(0.5)
  })

  it('mixes the two scenes around the cut', () => {
    const effects: Effect[] = [transition(3.6, 0.8)]
    expect(sceneTransitionAt(effects, scenes, 3.7)).toBeNull()
    const middle = sceneTransitionAt(effects, scenes, 4)!
    expect(middle.from).toBe(scenes[0])
    expect(middle.to).toBe(scenes[1])
    expect(middle.progress).toBeCloseTo(0.5)
  })

  it('can be put on every cut at once, centred on it', () => {
    const added = transitionsAtSceneCuts('slide', scenes, [], 10, newId)
    expect(added).toHaveLength(2)
    expect(added[0]).toMatchObject({ kind: 'transition', style: 'slide_left' })
    expect(added[0]!.start_seconds + added[0]!.duration_seconds / 2).toBeCloseTo(4)
    expect(nearestSceneCut(scenes, 6)).toBe(4.5)
    expect(nearestSceneCut([scene(0, 10)], 6)).toBeNull()
  })
})

describe('time effects', () => {
  it('a dramatic moment slows down, filters and zooms', () => {
    const dramatic = createEffect('dramatic', 2, 10, newId)
    const expanded = expandEffects([dramatic])
    expect(expanded.map((effect) => effect.kind)).toEqual(['zoom', 'color_filter', 'speed'])
    expect(speedAt(expanded, 3)).toBe(0.5)
  })

  it('stops on a freeze frame at its start and on a replay at its end', () => {
    const freeze = createEffect('freeze', 2, 10, newId)
    const replay = createEffect('replay', 5, 10, newId) // ends at 7
    expect(timeEffectReached([freeze, replay], 1.9, 2.05)).toBe(freeze)
    expect(timeEffectReached([freeze, replay], 2, 2.1)).toBeNull() // already passed
    expect(timeEffectReached([freeze, replay], 6.95, 7.02)).toBe(replay)
  })

  it('a freeze frame keeps its duration at the end of the clip and zooms over the whole pause', () => {
    const freeze = createEffect('freeze', 9.9, 10, newId) as FreezeFrameEffect
    expect(freeze.duration_seconds).toBeCloseTo(1.2)
    expect(freezeZoom(freeze)).toMatchObject({ motion: 'progressive', duration_seconds: 1.2 })
    expect(freezeZoom({ ...freeze, zoom_factor: 1 })).toBeNull()
  })
})
