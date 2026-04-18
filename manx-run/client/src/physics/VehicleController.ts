/**
 * VehicleController — Rapier3D DynamicRayCastVehicleController wrapper.
 *
 * Manages physics world, terrain collider, and driveable vehicle.
 * Runs on main thread for M0; will migrate to Web Worker later.
 */
import * as RAPIER from '@dimforge/rapier3d-compat';
import * as THREE from 'three';

export interface VehicleState {
  position: THREE.Vector3;
  quaternion: THREE.Quaternion;
  linearVelocity: THREE.Vector3;
  speed: number;
  wheelPositions: THREE.Vector3[];
  wheelRotations: number[];
}

export interface HeightmapConfig {
  data: Uint16Array;
  width: number;  // point count (e.g. 513)
  min: number;
  max: number;
  tileSize: number;
  originX: number;
  originZ: number;
}

export class VehicleController {
  private world!: RAPIER.World;
  private chassis!: RAPIER.RigidBody;
  private vehicle!: RAPIER.DynamicRayCastVehicleController;

  async init(heightmap?: HeightmapConfig): Promise<void> {
    await RAPIER.init();

    this.world = new RAPIER.World({ x: 0, y: -9.81, z: 0 });

    if (heightmap) {
      this._createHeightfield(heightmap);
    } else {
      this._createFlatGround();
    }

    // Chassis
    const chassisDesc = RAPIER.RigidBodyDesc.dynamic()
      .setTranslation(500, 20, 500)
      .setLinearDamping(0.5)
      .setAngularDamping(0.8);
    this.chassis = this.world.createRigidBody(chassisDesc);

    const chassisCollider = RAPIER.ColliderDesc.cuboid(1.0, 0.5, 2.2);
    chassisCollider.setDensity(150);
    this.world.createCollider(chassisCollider, this.chassis);

    // Vehicle controller
    this.vehicle = this.world.createVehicleController(this.chassis);
    this.vehicle.indexUpAxis = 1;
    // @ts-ignore — Rapier JS binding has unusual setter syntax
    this.vehicle.setIndexForwardAxis = 2;

    const down = { x: 0, y: -1, z: 0 };
    const axle = { x: -1, y: 0, z: 0 };

    // 4 wheels: FL, FR, RL, RR
    this.vehicle.addWheel({ x: -0.85, y: 0, z: 1.5 }, down, axle, 0.4, 0.35);
    this.vehicle.addWheel({ x: 0.85, y: 0, z: 1.5 }, down, axle, 0.4, 0.35);
    this.vehicle.addWheel({ x: -0.85, y: 0, z: -1.4 }, down, axle, 0.4, 0.35);
    this.vehicle.addWheel({ x: 0.85, y: 0, z: -1.4 }, down, axle, 0.4, 0.35);

    for (let i = 0; i < 4; i++) {
      this.vehicle.setWheelSuspensionStiffness(i, 40);
      this.vehicle.setWheelMaxSuspensionTravel(i, 0.3);
      this.vehicle.setWheelMaxSuspensionForce(i, 100000);
      this.vehicle.setWheelSuspensionCompression(i, 2.4);
      this.vehicle.setWheelSuspensionRelaxation(i, 2.4);
      this.vehicle.setWheelFrictionSlip(i, 2.0);
      this.vehicle.setWheelSideFrictionStiffness(i, 1.0);
    }
  }

  step(dt: number, throttle: number, brake: number, steer: number, handbrake: boolean): void {
    const maxSteer = 0.5;
    this.vehicle.setWheelSteering(0, steer * maxSteer);
    this.vehicle.setWheelSteering(1, steer * maxSteer);

    // Rear-wheel drive
    const engineForce = throttle * 4000;
    this.vehicle.setWheelEngineForce(2, engineForce);
    this.vehicle.setWheelEngineForce(3, engineForce);

    const brakeForce = brake * 800 + (handbrake ? 3000 : 0);
    for (let i = 0; i < 4; i++) {
      this.vehicle.setWheelBrake(i, brakeForce);
    }

    this.world.step();
    this.vehicle.updateVehicle(dt);
  }

  getState(): VehicleState {
    const t = this.chassis.translation();
    const r = this.chassis.rotation();
    const v = this.chassis.linvel();

    const wheelPositions: THREE.Vector3[] = [];
    const wheelRotations: number[] = [];
    for (let i = 0; i < 4; i++) {
      const hp = this.vehicle.wheelHardPoint(i);
      const sl = this.vehicle.wheelSuspensionLength(i) ?? 0;
      wheelPositions.push(new THREE.Vector3(hp?.x ?? 0, (hp?.y ?? 0) - sl, hp?.z ?? 0));
      wheelRotations.push(this.vehicle.wheelRotation(i) ?? 0);
    }

    return {
      position: new THREE.Vector3(t.x, t.y, t.z),
      quaternion: new THREE.Quaternion(r.x, r.y, r.z, r.w),
      linearVelocity: new THREE.Vector3(v.x, v.y, v.z),
      speed: this.vehicle.currentVehicleSpeed(),
      wheelPositions,
      wheelRotations,
    };
  }

  reset(px: number, py: number, pz: number): void {
    this.chassis.setTranslation({ x: px, y: py, z: pz }, true);
    this.chassis.setRotation({ w: 1, x: 0, y: 0, z: 0 }, true);
    this.chassis.setLinvel({ x: 0, y: 0, z: 0 }, true);
    this.chassis.setAngvel({ x: 0, y: 0, z: 0 }, true);
  }

  dispose(): void {
    this.world.free();
  }

  private _createFlatGround(): void {
    const groundBody = this.world.createRigidBody(
      RAPIER.RigidBodyDesc.fixed().setTranslation(500, -0.5, 500),
    );
    this.world.createCollider(
      RAPIER.ColliderDesc.cuboid(600, 0.5, 600),
      groundBody,
    );
  }

  /**
   * Build a Rapier heightfield collider from the tile heightmap.
   *
   * IMPORTANT: Rapier's heightfield nrows/ncols are **cell counts**,
   * so the heights array needs (nrows+1) × (ncols+1) points.
   * Our heightmap is 513×513 points → 512×512 cells.
   *
   * We downsample by 4× for physics performance → 129×129 points = 128×128 cells.
   */
  private _createHeightfield(cfg: HeightmapConfig): void {
    const { data, width, min, max, tileSize, originX, originZ } = cfg;
    const heightRange = max - min;

    // Downsample: sample every 4th point → 513 → 129 points (128 cells)
    const step = 4;
    const sampleCount = Math.ceil(width / step); // ~129 points
    const cellRows = sampleCount - 1; // 128 cells
    const cellCols = cellRows;

    // Build row-major heights array of sampleCount × sampleCount points
    const heights = new Float32Array(sampleCount * sampleCount);
    for (let r = 0; r < sampleCount; r++) {
      for (let c = 0; c < sampleCount; c++) {
        const srcRow = Math.min(r * step, width - 1);
        const srcCol = Math.min(c * step, width - 1);
        const idx = srcRow * width + srcCol;
        heights[r * sampleCount + c] = (data[idx] / 65535) * heightRange + min;
      }
    }

    // Rapier wants column-major order: heights[col * sampleCount + row]
    const rapierHeights = new Float32Array(sampleCount * sampleCount);
    for (let row = 0; row < sampleCount; row++) {
      for (let col = 0; col < sampleCount; col++) {
        rapierHeights[col * sampleCount + row] = heights[row * sampleCount + col];
      }
    }

    const scaleX = tileSize / cellCols;
    const scaleZ = tileSize / cellRows;

    const hfDesc = RAPIER.ColliderDesc.heightfield(
      cellRows,   // nrows = number of cells
      cellCols,   // ncols = number of cells
      rapierHeights,
      { x: scaleX, y: 1, z: scaleZ },
    );

    // Heightfield is centered at its position, so place it at tile center
    hfDesc.setTranslation(originX + tileSize / 2, 0, originZ + tileSize / 2);

    const groundBody = this.world.createRigidBody(RAPIER.RigidBodyDesc.fixed());
    this.world.createCollider(hfDesc, groundBody);
  }
}
