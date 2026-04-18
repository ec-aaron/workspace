/**
 * Clock — Fixed-timestep game loop with accumulator.
 * Prevents physics instability from variable frame rates.
 */
export class Clock {
  private fixedStep: number;
  private maxFrameTime: number;
  private lastTime: number = 0;
  private accumulator: number = 0;

  constructor(fixedStep = 1 / 60, maxFrameTime = 0.25) {
    this.fixedStep = fixedStep;
    this.maxFrameTime = maxFrameTime;
  }

  /**
   * Call once per RAF. Returns the wall-clock delta (capped) for interpolation.
   */
  tick(): number {
    const now = performance.now() / 1000;
    if (this.lastTime === 0) {
      this.lastTime = now;
      return this.fixedStep;
    }

    let dt = now - this.lastTime;
    this.lastTime = now;

    // Clamp to prevent spiral of death
    if (dt > this.maxFrameTime) dt = this.maxFrameTime;

    this.accumulator += dt;

    // Consume fixed steps
    while (this.accumulator >= this.fixedStep) {
      this.accumulator -= this.fixedStep;
    }

    return dt;
  }

  /** Reset clock (e.g. after unfocus). */
  reset(): void {
    this.lastTime = 0;
    this.accumulator = 0;
  }
}
