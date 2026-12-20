import { defineStore } from 'pinia'
import { ref, shallowRef } from 'vue'
import type { ActiveTimeEffect } from '@/domain/timeEffects'

/** Playback state of the source video, shared by the stage, the timeline and the preview. */
export const usePlayerStore = defineStore('player', () => {
  const videoElement = shallowRef<HTMLVideoElement | null>(null)
  const currentTime = ref(0)
  const duration = ref(0)
  const isPlaying = ref(false)
  // A freeze frame or an instant replay being played: it pauses and moves the video by itself,
  // which must not look like the user pausing or seeking.
  const activeTimeEffect = shallowRef<ActiveTimeEffect | null>(null)

  function onVideoPlay(): void {
    isPlaying.value = true
  }

  function onVideoPause(): void {
    if (!activeTimeEffect.value) isPlaying.value = false
  }

  /** The user takes control back: the freeze frame or replay being played stops. */
  function stopTimeEffect(): void {
    if (!activeTimeEffect.value) return
    activeTimeEffect.value = null
    isPlaying.value = !(videoElement.value?.paused ?? true)
  }

  function attach(element: HTMLVideoElement | null): void {
    videoElement.value = element
    currentTime.value = 0
    isPlaying.value = false
    activeTimeEffect.value = null
  }

  function seek(timeSeconds: number): void {
    const element = videoElement.value
    if (!element) return
    stopTimeEffect()
    const bounded = Math.min(Math.max(timeSeconds, 0), element.duration || duration.value)
    element.currentTime = bounded
    currentTime.value = bounded
  }

  function play(): void {
    void videoElement.value?.play()
  }

  function pause(): void {
    videoElement.value?.pause()
    stopTimeEffect()
  }

  function togglePlayback(): void {
    const element = videoElement.value
    if (!element) return
    if (activeTimeEffect.value) {
      element.pause()
      stopTimeEffect()
    } else if (element.paused) void element.play()
    else element.pause()
  }

  function stepFrames(frameCount: number, frameRate: number): void {
    videoElement.value?.pause()
    seek(currentTime.value + frameCount / frameRate)
  }

  return {
    videoElement,
    currentTime,
    duration,
    isPlaying,
    activeTimeEffect,
    attach,
    onVideoPlay,
    onVideoPause,
    seek,
    play,
    pause,
    togglePlayback,
    stepFrames,
  }
})
