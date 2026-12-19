/** 75.25 -> "1:15.25" */
export function formatTime(seconds: number): string {
  const safeSeconds = Math.max(seconds, 0)
  const minutes = Math.floor(safeSeconds / 60)
  const remainder = (safeSeconds % 60).toFixed(2).padStart(5, '0')
  return `${minutes}:${remainder}`
}
