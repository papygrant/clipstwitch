import { defineStore } from 'pinia'
import { ref, shallowRef } from 'vue'

/** Playback state of the source video, shared by the stage, the timeline and the preview. */
export const usePlayerStore = defineStore('player', () => {
  const videoElement = shallowRef<HTMLVideoElement | null>(null)
  const currentTime = ref(0)
  const duration = ref(0)
  const isPlaying = ref(false)

  function attach(element: HTMLVideoElement | null): void {
    videoElement.value = element
    currentTime.value = 0
    isPlaying.value = false
  }

  function seek(timeSeconds: number): void {
    const element = videoElement.value
    if (!element) return
    const bounded = Math.min(Math.max(timeSeconds, 0), element.duration || duration.value)
    element.currentTime = bounded
    currentTime.value = bounded
  }

  function play(): void {
    void videoElement.value?.play()
  }

  function pause(): void {
    videoElement.value?.pause()
  }

  function togglePlayback(): void {
    const element = videoElement.value
    if (!element) return
    if (element.paused) void element.play()
    else element.pause()
  }

  function stepFrames(frameCount: number, frameRate: number): void {
    videoElement.value?.pause()
    seek(currentTime.value + frameCount / frameRate)
  }

  return { videoElement, currentTime, duration, isPlaying, attach, seek, play, pause, togglePlayback, stepFrames }
})
