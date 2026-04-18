/**
 * InputManager — Keyboard input for vehicle control.
 *
 * WASD + Space (handbrake) + V (toggle view) + R (reset car).
 */
export interface InputState {
  throttle: number;   // 0 or 1
  brake: number;      // 0 or 1
  steerLeft: number;  // 0 or 1
  steerRight: number; // 0 or 1
  handbrake: boolean;
  toggleView: boolean; // V pressed this frame
  resetCar: boolean;   // R pressed this frame
}

export class InputManager {
  private _keys = new Set<string>();
  private _justPressed = new Set<string>();

  constructor() {
    window.addEventListener('keydown', (e) => {
      if (!this._keys.has(e.code)) this._justPressed.add(e.code);
      this._keys.add(e.code);
    });
    window.addEventListener('keyup', (e) => {
      this._keys.delete(e.code);
    });
  }

  /** Read and consume the current input state for one frame. */
  read(): InputState {
    const k = this._keys;
    const throttle = k.has('KeyW') || k.has('ArrowUp') ? 1 : 0;
    const brake = k.has('KeyS') || k.has('ArrowDown') ? 1 : 0;
    const steerLeft = k.has('KeyA') || k.has('ArrowLeft') ? 1 : 0;
    const steerRight = k.has('KeyD') || k.has('ArrowRight') ? 1 : 0;
    const handbrake = k.has('Space');
    const toggleView = this._justPressed.has('KeyV');
    const resetCar = this._justPressed.has('KeyR');
    this._justPressed.clear();

    return { throttle, brake, steerLeft, steerRight, handbrake, toggleView, resetCar };
  }

  /** Computed steer: left = -1, right = +1 */
  getSteer(input: InputState): number {
    return input.steerRight - input.steerLeft;
  }
}
