import { onBeforeUnmount, watch } from 'vue'
import { mediaApi } from '@/api/mediaApi'
import { expandEffects, speedAt } from '@/domain/effects'
import { useEditorStore } from '@/stores/editorStore'
import { usePlayerStore } from '@/stores/playerStore'

/**
 * Plays the effects that change the playback itself during the preview: the sounds, and slow
 * motion / fast forward (the source video's playback speed follows the speed effects, and the
 * replay speed during an instant replay).
 */
export function useEffectPlayback() {
  const editor = useEditorStore()
  const player = usePlayerStore()
  const playingSounds = new Set<HTMLAudioElement>()
  let previousTime = 0

  function stopSounds(): void {
    for (const sound of playingSounds) sound.pause()
    playingSounds.clear()
  }

  function startSoundsBetween(fromSeconds: number, toSeconds: number): void {
    for (const effect of editor.project?.effects ?? []) {
      if (effect.kind !== 'sound' || !effect.media_id) continue
      if (effect.start_seconds < fromSeconds || effect.start_seconds >= toSeconds) continue
      const sound = new Audio(mediaApi.fileUrl(effect.media_id))
      sound.volume = Math.min(effect.volume, 1)
      sound.playbackRate = speedAt(expandEffects(editor.project!.effects), effect.start_seconds)
      playingSounds.add(sound)
      sound.onended = () => playingSounds.delete(sound)
      // The sound stops at the end of its effect, like in the export.
      setTimeout(() => sound.pause(), (effect.duration_seconds * 1000) / sound.playbackRate)
      void sound.play()
    }
  }

  watch(
    () => player.currentTime,
    (time) => {
      const video = player.videoElement
      if (video && editor.project) {
        const active = player.activeTimeEffect
        const speed =
          active?.phase === 'replay' ? active.effect.replay_speed : speedAt(expandEffects(editor.project.effects), time)
        if (video.playbackRate !== speed) video.playbackRate = speed
      }
      // Only while playing forward: a seek or a pause does not trigger sounds.
      const elapsed = time - previousTime
      if (player.isPlaying && elapsed > 0 && elapsed < 0.5) startSoundsBetween(previousTime, time)
      previousTime = time
    },
  )
  watch(
    () => player.isPlaying,
    (isPlaying) => {
      if (!isPlaying) stopSounds()
    },
  )
  onBeforeUnmount(() => {
    stopSounds()
    if (player.videoElement) player.videoElement.playbackRate = 1
  })
}
