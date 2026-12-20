import { onBeforeUnmount, watch } from 'vue'
import { mediaApi } from '@/api/mediaApi'
import { useEditorStore } from '@/stores/editorStore'
import { usePlayerStore } from '@/stores/playerStore'

// The music may drift from the video by this much before it is put back in place.
const MAXIMUM_DRIFT_SECONDS = 0.3

/** Plays the background music during the preview, in time with the clip (looped, like the export). */
export function useMusicPlayback() {
  const editor = useEditorStore()
  const player = usePlayerStore()
  const music = new Audio()
  music.loop = true

  function expectedMusicTime(): number {
    const elapsed = Math.max(player.currentTime - editor.trim.start, 0)
    return music.duration > 0 ? elapsed % music.duration : elapsed
  }

  function sync(): void {
    const audio = editor.project?.audio
    if (!audio?.music_media_id || !player.isPlaying) {
      music.pause()
      return
    }
    const source = mediaApi.fileUrl(audio.music_media_id)
    if (!music.src.endsWith(source)) music.src = source
    music.volume = Math.min(audio.music_volume, 1)
    if (Math.abs(music.currentTime - expectedMusicTime()) > MAXIMUM_DRIFT_SECONDS) music.currentTime = expectedMusicTime()
    if (music.paused) void music.play().catch(() => undefined)
  }

  watch(() => [player.isPlaying, editor.project?.audio], sync, { deep: true })
  // Seeking while playing moves the music too.
  watch(
    () => player.currentTime,
    () => {
      if (player.isPlaying && Math.abs(music.currentTime - expectedMusicTime()) > MAXIMUM_DRIFT_SECONDS * 3) sync()
    },
  )
  onBeforeUnmount(() => {
    music.pause()
    music.removeAttribute('src')
  })
}
