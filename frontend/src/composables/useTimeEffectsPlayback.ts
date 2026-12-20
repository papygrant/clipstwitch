import { onBeforeUnmount, watch } from 'vue'
import { effectEnd } from '@/domain/effects'
import { REWIND_SECONDS, timeEffectReached } from '@/domain/timeEffects'
import type { FreezeFrameEffect, InstantReplayEffect } from '@/domain/types'
import { useEditorStore } from '@/stores/editorStore'
import { usePlayerStore } from '@/stores/playerStore'

// Longest jump of the playhead still counted as playing (a longer one is a seek).
const MAXIMUM_PLAYING_STEP_SECONDS = 0.5

/**
 * Plays the freeze frames and the instant replays during the preview, like the export does
 * (backend/clipstwitch/domain/playback_timeline.py):
 * - a freeze frame pauses the video at its start for its duration (the preview zooms in);
 * - an instant replay, once its moment has played, rewinds it quickly, then plays it again at
 *   its replay speed, then the video goes on.
 * Pausing or seeking stops what is being played.
 */
export function useTimeEffectsPlayback() {
  const editor = useEditorStore()
  const player = usePlayerStore()
  let previousTime = player.currentTime
  let animationFrame = 0

  /** Plays the video again; refused when the user paused meanwhile, which is fine. */
  function resume(video: HTMLVideoElement): void {
    video.play().catch(() => undefined)
  }

  /** Calls `onProgress` with 0..1 at every frame for `durationSeconds`, then `onDone`. */
  function animate(durationSeconds: number, onProgress: (progress: number) => void, onDone: () => void): void {
    const startedAt = performance.now()
    const step = () => {
      if (!player.activeTimeEffect) return // stopped by the user
      const progress = Math.min((performance.now() - startedAt) / 1000 / durationSeconds, 1)
      onProgress(progress)
      if (progress < 1) animationFrame = requestAnimationFrame(step)
      else onDone()
    }
    animationFrame = requestAnimationFrame(step)
  }

  function playFreeze(video: HTMLVideoElement, effect: FreezeFrameEffect): void {
    player.activeTimeEffect = { phase: 'freeze', effect, progress: 0 }
    video.pause()
    video.currentTime = effect.start_seconds
    animate(
      effect.duration_seconds,
      (progress) => (player.activeTimeEffect = { phase: 'freeze', effect, progress }),
      () => {
        player.activeTimeEffect = null
        resume(video)
      },
    )
  }

  function playReplay(video: HTMLVideoElement, effect: InstantReplayEffect): void {
    const playAgain = () => {
      player.activeTimeEffect = { phase: 'replay', effect }
      video.currentTime = effect.start_seconds
      video.playbackRate = effect.replay_speed
      resume(video)
    }
    if (!effect.show_rewind) return playAgain()
    player.activeTimeEffect = { phase: 'rewind', effect }
    video.pause()
    const end = effectEnd(effect)
    animate(REWIND_SECONDS, (progress) => (video.currentTime = end - effect.duration_seconds * progress), playAgain)
  }

  watch(
    () => player.currentTime,
    (time) => {
      const active = player.activeTimeEffect
      const video = player.videoElement
      if (active?.phase === 'replay' && time >= effectEnd(active.effect)) {
        player.activeTimeEffect = null // the replay is over: the video simply goes on
      } else if (!active && video && editor.project && player.isPlaying) {
        const elapsed = time - previousTime
        const reached =
          elapsed > 0 && elapsed < MAXIMUM_PLAYING_STEP_SECONDS
            ? timeEffectReached(editor.project.effects, previousTime, time)
            : null
        if (reached?.kind === 'freeze') playFreeze(video, reached)
        else if (reached?.kind === 'replay') playReplay(video, reached)
      }
      previousTime = time
    },
  )
  watch(
    () => player.activeTimeEffect,
    (active) => {
      if (!active) cancelAnimationFrame(animationFrame)
    },
  )
  onBeforeUnmount(() => {
    cancelAnimationFrame(animationFrame)
    player.activeTimeEffect = null
  })
}
