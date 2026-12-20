import { describe, expect, it } from 'vitest'
import { trimBounds, withTrimEnd, withTrimStart } from '../trim'

describe('clip trim', () => {
  it('covers the whole video by default', () => {
    expect(trimBounds({ start_seconds: 0, end_seconds: null }, 10)).toEqual({ start: 0, end: 10 })
  })

  it('rounds to the tenth of a second and keeps half a second at least', () => {
    const trim = withTrimStart({ start_seconds: 0, end_seconds: 5 }, 2.34, 10)
    expect(trim.start_seconds).toBe(2.3)
    expect(withTrimStart(trim, 9, 10).start_seconds).toBe(4.5)
    expect(withTrimEnd(trim, 1, 10).end_seconds).toBe(2.8)
  })

  it('goes back to "up to the end" when the end reaches the end of the video', () => {
    expect(withTrimEnd({ start_seconds: 0, end_seconds: 5 }, 10, 10).end_seconds).toBeNull()
  })
})
