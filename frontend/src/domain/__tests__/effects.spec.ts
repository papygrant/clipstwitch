import { describe, expect, it } from 'vitest'
import {
  assignTimelineRows,
  createEffect,
  speedAt,
  transitionsAtSceneCuts,
} from '../effects'
import { fadeWeightAt, flashWeightAt, overlayAppearanceAt, zapWeightsAt, zoomFactorAt } from '../effectCurves'
import type { Effect, Scene, ZoomEffect } from '../types'

let counter = 0
const newId = () => `id${counter++}`
const FULL = { x: 0, y: 0, width: 1, height: 1 }
const scene = (start: number, end: number): Scene => ({
  id: newId(),
  start_seconds: start,
  end_seconds: end,
  layout: 'single',
  cam_crop: null,
  extra_captures: [],
  cam_alignment: { x: 0.5, y: 0.5 },
  game_alignment: { x: 0.5, y: 0.5 },
  game_crop: FULL,
})

describe('effects', () => {
  it('creates an effect at the playhead, kept inside the video', () => {
    const effect = createEffect('text', 9.5, 10, newId)
    expect(effect.kind).toBe('text')
    expect(effect.start_seconds).toBe(9.5)
    expect(effect.duration_seconds).toBeCloseTo(0.5)
  })

  it('adds one transition per scene cut, and not twice', () => {
    const scenes = [scene(0, 3), scene(3, 7), scene(7, 10)]
    const fades = transitionsAtSceneCuts('fade_black', scenes, [], 10, newId)
    expect(fades.map((fade) => fade.start_seconds)).toEqual([2.6, 6.6])
    expect(transitionsAtSceneCuts('fade_black', scenes, fades, 10, newId)).toEqual([])
  })

  it('gives the speed of the effect playing at a time', () => {
    const effects: Effect[] = [{ ...createEffect('speed', 2, 10, newId), factor: 0.5 } as Effect]
    expect(speedAt(effects, 1)).toBe(1)
    expect(speedAt(effects, 3)).toBe(0.5)
  })

  it('puts overlapping effects on different timeline rows', () => {
    const first = createEffect('flash', 1, 10, newId)
    const second = { ...createEffect('zoom', 1.1, 10, newId) }
    const third = createEffect('shake', 5, 10, newId)
    const rows = assignTimelineRows([first, second, third])
    expect([rows.get(first.id), rows.get(second.id), rows.get(third.id)]).toEqual([0, 1, 0])
  })
})

describe('effect curves (same as the export)', () => {
  it('fades a flash out and dips a fade at its middle', () => {
    expect(flashWeightAt(1, 0.4, 0)).toBe(1)
    expect(flashWeightAt(1, 0.4, 0.4)).toBe(0)
    expect(fadeWeightAt('dip', 1, 0.5)).toBe(1)
    expect(fadeWeightAt('dip', 1, 0)).toBe(0)
  })

  it('clears the zap static before the colour glitches', () => {
    expect(zapWeightsAt(1, 0)).toEqual({ static: 1, glitch: 1 })
    const middle = zapWeightsAt(1, 0.5)
    expect(middle.static).toBeLessThan(middle.glitch)
    expect(zapWeightsAt(1, 1).glitch).toBe(0)
  })

  it('grows a progressive zoom smoothly up to its factor', () => {
    const zoom = { ...createEffect('zoom', 0, 10, newId), motion: 'progressive', zoom_factor: 2 } as ZoomEffect
    expect(zoomFactorAt(zoom, 0)).toBe(1)
    expect(zoomFactorAt(zoom, zoom.duration_seconds)).toBe(2)
    expect(zoomFactorAt({ ...zoom, motion: 'punch' }, 0)).toBe(2)
  })

  it('pops a text in with a small bounce, then fades it out at the end', () => {
    expect(overlayAppearanceAt('pop', 2, 0).scale).toBeCloseTo(0.4)
    expect(overlayAppearanceAt('pop', 2, 0.18).scale).toBeCloseTo(1.15)
    expect(overlayAppearanceAt('pop', 2, 1).scale).toBe(1)
    expect(overlayAppearanceAt('pop', 2, 1.9).opacity).toBeCloseTo(0.4)
    expect(overlayAppearanceAt('slide', 2, 0).slideProgress).toBe(0)
  })
})
