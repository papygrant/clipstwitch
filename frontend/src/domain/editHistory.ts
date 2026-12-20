// Undo / redo: a stack of past states and a stack of undone states.

const DEFAULT_LIMIT = 100

export class EditHistory<State> {
  private readonly undoStack: State[] = []
  private readonly redoStack: State[] = []

  constructor(private readonly limit = DEFAULT_LIMIT) {}

  get canUndo(): boolean {
    return this.undoStack.length > 0
  }

  get canRedo(): boolean {
    return this.redoStack.length > 0
  }

  /** Remember the state as it was before a change. A new change forgets what was undone. */
  record(stateBeforeChange: State): void {
    this.undoStack.push(stateBeforeChange)
    if (this.undoStack.length > this.limit) this.undoStack.shift()
    this.redoStack.length = 0
  }

  /** The state to go back to, or ``undefined``. ``currentState`` can then be redone. */
  undo(currentState: State): State | undefined {
    const previous = this.undoStack.pop()
    if (previous !== undefined) this.redoStack.push(currentState)
    return previous
  }

  redo(currentState: State): State | undefined {
    const next = this.redoStack.pop()
    if (next !== undefined) this.undoStack.push(currentState)
    return next
  }

  clear(): void {
    this.undoStack.length = 0
    this.redoStack.length = 0
  }
}
