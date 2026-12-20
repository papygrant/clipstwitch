import { watch } from 'vue'
import { useEditorStore } from '@/stores/editorStore'
import { usePlayerStore } from '@/stores/playerStore'

/**
 * Playback stays inside the exported part of the clip: it stops at the end of the trim, and
 * starting it from outside the trim jumps to its start.
 */
export function useTrimmedPlayback() {
  const editor = useEditorStore()
  const player = usePlayerStore()

  watch(
    () => player.isPlaying,
    (isPlaying) => {
      const { start, end } = editor.trim
      const time = player.currentTime
      if (isPlaying && (time < start - 0.05 || time >= end - 0.05)) player.seek(start)
    },
  )
  watch(
    () => player.currentTime,
    (time) => {
      if (player.isPlaying && time >= editor.trim.end) {
        player.pause()
        player.seek(editor.trim.end)
      }
    },
  )
}
