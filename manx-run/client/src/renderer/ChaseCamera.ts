/**
 * ChaseCamera — Third-person camera that follows the vehicle.
 *
 * Smoothly interpolates position and look-at target to create a
 * cinematic follow-cam effect.
 */
import * as THREE from 'three';

export class ChaseCamera {
  private _target = new THREE.Vector3();
  private _currentPos = new THREE.Vector3(0, 8, -15);
  private _currentLookAt = new THREE.Vector3();
  private _lerpFactor = 0.06;

  /** Desired offset from the car, in car-local space. */
  private _offset = new THREE.Vector3(0, 6, -14);

  /** Snap the camera immediately to a new position (e.g. on reset). */
  snap(position: THREE.Vector3, quaternion: THREE.Quaternion): void {
    const offset = this._offset.clone().applyQuaternion(quaternion);
    this._currentPos.copy(position).add(offset);
    this._currentLookAt.copy(position);
  }

  update(
    carPos: THREE.Vector3,
    carQuat: THREE.Quaternion,
    camera: THREE.PerspectiveCamera,
    dt: number,
  ): void {
    // Target position: offset behind and above the car, rotated by car orientation
    const offset = this._offset.clone().applyQuaternion(carQuat);
    const desiredPos = carPos.clone().add(offset);

    // Smooth follow
    const lerpFactor = 1 - Math.pow(1 - this._lerpFactor, dt * 60);
    this._currentPos.lerp(desiredPos, lerpFactor);
    this._target.lerp(carPos, lerpFactor * 1.4);

    camera.position.copy(this._currentPos);
    camera.lookAt(this._target);
  }

  set offset(v: THREE.Vector3) {
    this._offset.copy(v);
  }
}
