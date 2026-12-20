import { ref, type Ref } from 'vue'
import { EditHistory } from '@/domain/editHistory'
import type { Project } from '@/domain/types'

/** Changes closer together than this are undone together (a drag, typing a word). */
const GROUP_IDLE_MS = 500

type Snapshot<Field extends keyof Project> = Pick<Project, Field>

/**
 * Undo / redo for the editor store. The store tells it about each change (``noteChange``); a
 * series of quick changes becomes one step. Undoing puts the remembered fields back and lets the
 * store save them (``onRestored``).
 */
export function useEditHistory<Field extends keyof Project>(
  project: Ref<Project | null>,
  fields: readonly Field[],
  onRestored: (restoredFields: Field[]) => void,
) {
  const history = new EditHistory<Snapshot<Field>>()
  const canUndo = ref(false)
  const canRedo = ref(false)
  // The state before the current series of changes.
  let baseline: Snapshot<Field> | null = null
  let groupTimer: ReturnType<typeof setTimeout> | undefined
  let isRestoring = false

  function snapshot(): Snapshot<Field> {
    const current = project.value
    const picked = {} as Snapshot<Field>
    if (current) for (const field of fields) picked[field] = toPlain(current[field])
    return picked
  }

  function refreshFlags(): void {
    canUndo.value = history.canUndo
    canRedo.value = history.canRedo
  }

  function closeGroup(): void {
    if (groupTimer === undefined) return
    clearTimeout(groupTimer)
    groupTimer = undefined
    baseline = snapshot()
  }

  /** Called after each change of a project field. */
  function noteChange(field: keyof Project): void {
    if (isRestoring || !(fields as readonly (keyof Project)[]).includes(field)) return
    if (groupTimer === undefined && baseline) {
      history.record(baseline)
      refreshFlags()
    }
    clearTimeout(groupTimer)
    groupTimer = setTimeout(() => {
      groupTimer = undefined
      baseline = snapshot()
    }, GROUP_IDLE_MS)
  }

  /** Run a one-off action (add, delete, split...) as its own step, never merged with its neighbours. */
  function asSingleStep<Result>(action: () => Result): Result {
    closeGroup()
    const result = action()
    closeGroup()
    return result
  }

  /** A change made elsewhere (a template applied, a new detection): one step, if anything changed. */
  function recordExternalChange(stateBefore: Snapshot<Field>): void {
    closeGroup()
    const stateAfter = snapshot()
    if (JSON.stringify(stateBefore) !== JSON.stringify(stateAfter)) {
      history.record(stateBefore)
      refreshFlags()
    }
    baseline = stateAfter
  }

  function restore(state: Snapshot<Field>): void {
    const current = project.value
    if (!current) return
    const changedFields = fields.filter((field) => JSON.stringify(current[field]) !== JSON.stringify(state[field]))
    isRestoring = true
    try {
      for (const field of changedFields) current[field] = state[field]
      onRestored(changedFields)
    } finally {
      isRestoring = false
    }
    baseline = snapshot()
  }

  function undo(): void {
    closeGroup()
    const previous = history.undo(snapshot())
    if (previous) restore(previous)
    refreshFlags()
  }

  function redo(): void {
    closeGroup()
    const next = history.redo(snapshot())
    if (next) restore(next)
    refreshFlags()
  }

  /** Start a fresh history (a project was just opened). */
  function reset(): void {
    clearTimeout(groupTimer)
    groupTimer = undefined
    history.clear()
    baseline = snapshot()
    refreshFlags()
  }

  return { canUndo, canRedo, snapshot, noteChange, asSingleStep, recordExternalChange, undo, redo, reset }
}

/** Vue's reactive proxies cannot be cloned directly. */
function toPlain<Value>(value: Value): Value {
  return JSON.parse(JSON.stringify(value)) as Value
}
