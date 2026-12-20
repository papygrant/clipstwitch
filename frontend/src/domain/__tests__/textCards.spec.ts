import { describe, expect, it } from 'vitest'
import { endScreenOpacity, introOpacity } from '../textCards'
import type { EndScreen, IntroText } from '../types'

const intro = { enabled: true, duration_seconds: 3, fade_out_seconds: 0.5 } as IntroText
const endScreen = { enabled: true, duration_seconds: 2, fade_in_seconds: 0.5 } as EndScreen
const trim = { start: 2, end: 10 }

describe('text cards timing', () => {
  it('starts the intro at the start of the trimmed clip', () => {
    expect(introOpacity(intro, trim, 1)).toBe(0)
    expect(introOpacity(intro, trim, 2.1)).toBe(1)
    expect(introOpacity(intro, trim, 4.75)).toBeCloseTo(0.5)
    expect(introOpacity(intro, trim, 5.1)).toBe(0)
  })

  it('fades the end screen in before the end of the trimmed clip', () => {
    expect(endScreenOpacity(endScreen, trim, 7.9)).toBe(0)
    expect(endScreenOpacity(endScreen, trim, 8.25)).toBeCloseTo(0.5)
    expect(endScreenOpacity(endScreen, trim, 9.9)).toBe(1)
    expect(endScreenOpacity(endScreen, trim, 10.5)).toBe(0)
  })
})
