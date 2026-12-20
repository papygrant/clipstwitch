import { describe, expect, it } from 'vitest'
import { EditHistory } from '../editHistory'

describe('EditHistory', () => {
  it('goes back and forth between states', () => {
    const history = new EditHistory<number>()
    history.record(1)
    history.record(2)

    expect(history.undo(3)).toBe(2)
    expect(history.undo(2)).toBe(1)
    expect(history.canUndo).toBe(false)
    expect(history.redo(1)).toBe(2)
    expect(history.redo(2)).toBe(3)
    expect(history.canRedo).toBe(false)
  })

  it('forgets the undone states after a new change', () => {
    const history = new EditHistory<string>()
    history.record('a')
    history.undo('b')

    history.record('a')

    expect(history.canRedo).toBe(false)
  })

  it('keeps only the most recent states', () => {
    const history = new EditHistory<number>(2)
    history.record(1)
    history.record(2)
    history.record(3)

    expect(history.undo(4)).toBe(3)
    expect(history.undo(3)).toBe(2)
    expect(history.undo(2)).toBeUndefined()
  })
})
