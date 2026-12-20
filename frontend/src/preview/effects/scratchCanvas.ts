// A reusable off-screen copy of the preview, so an effect can redraw the picture transformed.

export class ScratchCanvas {
  private readonly canvas = document.createElement('canvas')
  private readonly context = this.canvas.getContext('2d')!

  /** Copy the current picture of `target` and return the copy. */
  snapshot(target: CanvasRenderingContext2D): HTMLCanvasElement {
    const { width, height } = target.canvas
    if (this.canvas.width !== width || this.canvas.height !== height) {
      this.canvas.width = width
      this.canvas.height = height
    }
    this.context.clearRect(0, 0, width, height)
    this.context.drawImage(target.canvas, 0, 0)
    return this.canvas
  }
}
