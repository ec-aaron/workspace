/**
 * App — Bootstrap, resize handling, and main game loop.
 */
import * as THREE from 'three';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import { Clock } from './Clock';
import { StatsOverlay } from '../debug/StatsOverlay';
import { TileStreamer } from '../renderer/TileStreamer';
import { InputManager } from './InputManager';
import { VehicleController } from '../physics/VehicleController';
import { CarMesh } from '../world/CarMesh';
import { ChaseCamera } from '../renderer/ChaseCamera';
import { HUD } from '../ui/HUD';

const PHYSICS_DT = 1 / 60;

export class App {
  private renderer: THREE.WebGLRenderer;
  private scene: THREE.Scene;
  private camera: THREE.PerspectiveCamera;
  private clock: Clock;
  private stats: StatsOverlay;
  private hud: HUD;
  private canvas: HTMLCanvasElement;

  private orbitControls!: OrbitControls;
  private chaseCam!: ChaseCamera;
  private mode: 'orbit' | 'drive' = 'orbit';

  private tileStreamer: TileStreamer | null = null;
  private input: InputManager;
  private vehicle!: VehicleController;
  private carMesh!: CarMesh;
  private physAccum = 0;
  private sun!: THREE.DirectionalLight;

  constructor(canvas: HTMLCanvasElement) {
    this.canvas = canvas;
    this.renderer = new THREE.WebGLRenderer({
      canvas,
      antialias: true,
      powerPreference: 'high-performance',
    });
    this.renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
    this.renderer.setSize(window.innerWidth, window.innerHeight);
    this.renderer.outputColorSpace = THREE.SRGBColorSpace;
    this.renderer.toneMapping = THREE.ACESFilmicToneMapping;
    this.renderer.toneMappingExposure = 1.2;
    this.renderer.shadowMap.enabled = true;
    this.renderer.shadowMap.type = THREE.PCFSoftShadowMap;

    this.scene = new THREE.Scene();
    this.scene.background = new THREE.Color(0x87ceeb);
    this.scene.fog = new THREE.FogExp2(0x9ec5e8, 0.0008);

    this.camera = new THREE.PerspectiveCamera(
      60,
      window.innerWidth / window.innerHeight,
      1,
      50000,
    );

    this.clock = new Clock();
    this.stats = new StatsOverlay(this.renderer, this.canvas);
    this.hud = new HUD();
    this.input = new InputManager();

    window.addEventListener('resize', this.onResize.bind(this));
  }

  async init(): Promise<void> {
    // Orbit camera — start close to car spawn
    this.camera.position.set(520, 50, 470);
    this.orbitControls = new OrbitControls(this.camera, this.canvas);
    this.orbitControls.target.set(500, 0, 500);
    this.orbitControls.enableDamping = true;
    this.orbitControls.dampingFactor = 0.08;
    this.orbitControls.maxPolarAngle = Math.PI / 2.05;
    this.orbitControls.minDistance = 10;
    this.orbitControls.maxDistance = 5000;
    this.orbitControls.update();

    // Chase camera
    this.chaseCam = new ChaseCamera();

    // Lighting
    const hemi = new THREE.HemisphereLight(0x9ec5e8, 0x3a5f0b, 0.6);
    this.scene.add(hemi);

    const sun = new THREE.DirectionalLight(0xfff4e0, 1.8);
    sun.position.set(300, 400, 200);
    sun.castShadow = true;
    sun.shadow.mapSize.set(2048, 2048);
    sun.shadow.camera.left = -200;
    sun.shadow.camera.right = 200;
    sun.shadow.camera.top = 200;
    sun.shadow.camera.bottom = -200;
    sun.shadow.camera.near = 1;
    sun.shadow.camera.far = 1200;
    sun.shadow.bias = -0.001;
    this.scene.add(sun);
    this.scene.add(sun.target);
    this.sun = sun;

    const ambient = new THREE.AmbientLight(0x404060, 0.3);
    this.scene.add(ambient);

    // Water plane
    const waterGeo = new THREE.PlaneGeometry(20000, 20000);
    waterGeo.rotateX(-Math.PI / 2);
    const waterMat = new THREE.MeshStandardMaterial({
      color: 0x1a6b8a,
      roughness: 0.1,
      metalness: 0.3,
      transparent: true,
      opacity: 0.85,
    });
    const water = new THREE.Mesh(waterGeo, waterMat);
    water.position.set(500, -0.5, 500);
    water.name = 'water';
    this.scene.add(water);

    // Tiles
    this.tileStreamer = new TileStreamer('/tiles/douglas/tileset.json');
    await this.tileStreamer.load(this.scene);

    // Vehicle physics — use heightfield collider when heightmap is available
    this.vehicle = new VehicleController();
    if (this.tileStreamer.heightmapData && this.tileStreamer.heightmapMeta) {
      await this.vehicle.init({
        data: this.tileStreamer.heightmapData,
        width: this.tileStreamer.heightmapMeta.width,
        min: this.tileStreamer.heightmapMeta.min,
        max: this.tileStreamer.heightmapMeta.max,
        tileSize: 1000,
        originX: 0,
        originZ: 0,
      });
    } else {
      await this.vehicle.init();
    }
    this.vehicle.reset(500, 10, 500);

    // Car visual
    this.carMesh = new CarMesh();
    this.scene.add(this.carMesh.group);

    // Sync initial position
    const st = this.vehicle.getState();
    this.carMesh.group.position.copy(st.position);
    this.carMesh.group.quaternion.copy(st.quaternion);
    this.chaseCam.snap(st.position, st.quaternion);

    this.showHint();
    document.getElementById('loading')?.classList.add('hidden');
    console.log('[Manx Run] App initialised');
  }

  run(): void {
    const loop = (): void => {
      requestAnimationFrame(loop);
      const dt = this.clock.tick();

      const inp = this.input.read();

      // Toggle orbit / drive mode
      if (inp.toggleView) {
        if (this.mode === 'orbit') {
          this.mode = 'drive';
          this.orbitControls.enabled = false;
          this.hud.show();
          this.carMesh.setArrowVisible(false);
          const st = this.vehicle.getState();
          this.chaseCam.snap(st.position, st.quaternion);
        } else {
          this.mode = 'orbit';
          this.orbitControls.enabled = true;
          this.orbitControls.target.copy(this.carMesh.group.position);
          this.hud.hide();
          this.carMesh.setArrowVisible(true);
        }
      }

      if (inp.resetCar && this.mode === 'drive') {
        this.vehicle.reset(500, 10, 500);
      }

      // Physics & sync
      if (this.mode === 'drive') {
        const steer = this.input.getSteer(inp);
        this.physAccum += dt;
        while (this.physAccum >= PHYSICS_DT) {
          this.vehicle.step(PHYSICS_DT, inp.throttle, inp.brake, steer, inp.handbrake);
          this.physAccum -= PHYSICS_DT;
        }

        const state = this.vehicle.getState();
        this.carMesh.group.position.copy(state.position);
        this.carMesh.group.quaternion.copy(state.quaternion);
        this.carMesh.updateWheels(state.wheelPositions, state.wheelRotations);
        this.chaseCam.update(state.position, state.quaternion, this.camera, dt);
        this.hud.update(state.speed, this.mode);

        // Move shadow camera to follow car
        this.sun.position.set(state.position.x + 100, 400, state.position.z + 60);
        this.sun.target.position.copy(state.position);
        this.sun.target.updateMatrixWorld();
      } else {
        this.orbitControls.update();
        this.hud.update(0, this.mode);
      }

      this.stats.update(this.tileStreamer?.loadedTileCount ?? 0);
      this.renderer.render(this.scene, this.camera);
    };
    requestAnimationFrame(loop);
  }

  private showHint(): void {
    const el = document.createElement('div');
    el.style.cssText =
      'position:fixed;bottom:16px;left:50%;transform:translateX(-50%);' +
      'font:14px system-ui,sans-serif;color:#fff;background:rgba(0,0,0,0.7);' +
      'padding:8px 16px;border-radius:6px;pointer-events:none;z-index:99;';
    el.textContent = 'V = toggle drive/orbit · WASD = drive · Space = handbrake · R = reset car';
    document.body.appendChild(el);
    setTimeout(() => el.remove(), 8000);
  }

  private onResize(): void {
    const w = window.innerWidth;
    const h = window.innerHeight;
    this.camera.aspect = w / h;
    this.camera.updateProjectionMatrix();
    this.renderer.setSize(w, h);
  }
}
