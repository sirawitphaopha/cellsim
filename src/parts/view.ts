import {
  Color,
  DirectionalLight,
  HemisphereLight,
  type InstancedMesh,
  type Material,
  type Mesh,
  NeutralToneMapping,
  type Object3D,
  PerspectiveCamera,
  PMREMGenerator,
  Scene,
  Vector3,
  WebGLRenderer,
  WebGLRenderTarget,
} from "three";
import { OrbitControls } from "three/addons/controls/OrbitControls.js";
import { RoomEnvironment } from "three/addons/environments/RoomEnvironment.js";
import { Bloom } from "../cell/bloom.ts";
import { glow, night, time } from "../cell/material.ts";

/** ไฟของโต๊ะ ตำแหน่งบนจอลบหนึ่งถึงหนึ่ง ที่เหลือเป็นเปอร์เซ็นต์ */
export interface Lighting {
  dark: boolean;
  x: number;
  y: number;
  power: number;
  around: number;
  glow: number;
}
export const DAY: Lighting = { dark: false, x: 0.35, y: 0.6, power: 100, around: 100, glow: 100 };
export const NIGHT: Lighting = { ...DAY, dark: true, power: 12, around: 8 };
const PAPER = new Color("#f8f0de");
const SPACE = new Color("#02040c");

/** สิ่งที่เมาส์ชี้ ผิวไหน กับชิ้นที่เท่าไรในผิวนั้น */
export interface Hit {
  mesh: Mesh | InstancedMesh;
  index: number;
}

/** ฉากเปล่าสว่าง กล้องหมุนรอบ และตัวถามว่าเมาส์ชี้ชิ้นไหน */
export class View {
  readonly scene = new Scene();
  readonly camera = new PerspectiveCamera(42, 1, 0.01, 4000);
  readonly orbit: OrbitControls;
  readonly renderer: WebGLRenderer;
  /** เฟืองเดินอยู่ไหม */
  running = true;
  lighting: Lighting = DAY;
  private readonly key = new DirectionalLight("#fff2da", 2.3);
  private readonly sky = new HemisphereLight("#ffffff", "#d8c3a0", 1.2);
  private readonly bloom: Bloom;
  private last = 0;
  private readonly watch: ResizeObserver;
  private readonly spot = new WebGLRenderTarget(1, 1);
  /** เรียกทุกเฟรมก่อนวาด */
  before: () => void = () => undefined;

  constructor(private readonly canvas: HTMLCanvasElement) {
    this.renderer = new WebGLRenderer({ canvas, antialias: true, powerPreference: "high-performance" });
    this.renderer.toneMapping = NeutralToneMapping;
    this.renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
    const gen = new PMREMGenerator(this.renderer);
    this.scene.environment = gen.fromScene(new RoomEnvironment(), 0.04).texture;
    this.scene.environmentIntensity = 0.7;
    gen.dispose();
    this.scene.add(this.sky, this.key, this.key.target);
    this.bloom = new Bloom(this.renderer, this.scene, this.camera);
    this.orbit = new OrbitControls(this.camera, canvas);
    this.orbit.enableDamping = true;
    this.shine(DAY);
    this.watch = new ResizeObserver(() => this.resize());
    this.watch.observe(canvas);
    this.resize();
    this.renderer.setAnimationLoop((t) => this.tick(t));
  }

  shine(l: Lighting): void {
    this.lighting = l;
    this.scene.background = l.dark ? SPACE : PAPER;
    this.scene.environmentIntensity = (0.7 * l.around) / 100;
    this.sky.intensity = (1.2 * l.around) / 100;
    this.key.intensity = (2.3 * l.power) / 100;
    night.value = l.dark ? 1 : 0;
    glow.value = l.glow / 100;
  }

  /** ไฟเกาะกับจอ หมุนชิ้นแล้วไฟยังมาจากทิศเดิม */
  private aim(): void {
    const { x, y } = this.lighting;
    this.key.position
      .set(x, y, Math.sqrt(Math.max(0, 1 - x * x - y * y)))
      .applyQuaternion(this.camera.quaternion)
      .add(this.orbit.target);
    this.key.target.position.copy(this.orbit.target);
  }

  private resize(): void {
    const { clientWidth: w, clientHeight: h } = this.canvas;
    if (!w || !h) return;
    this.renderer.setSize(w, h, false);
    this.camera.aspect = w / h;
    this.camera.updateProjectionMatrix();
  }

  /** จัดกล้องให้เห็นทรงกลมรัศมี `r` รอบจุดกลางพอดี จอแนวตั้งต้องถอยไกลกว่า */
  frame(at: Vector3, r: number, from = new Vector3(0.75, 0.55, 1)): void {
    const half = Math.tan((this.camera.fov * Math.PI) / 360) * Math.min(1, this.camera.aspect);
    this.orbit.target.copy(at);
    this.camera.position
      .copy(from)
      .normalize()
      .multiplyScalar((r / half) * 1.12)
      .add(at);
    this.camera.near = r / 400;
    this.camera.far = r * 60;
    this.camera.updateProjectionMatrix();
    this.orbit.minDistance = r / 60;
    this.orbit.maxDistance = r * 24;
    this.orbit.update();
  }

  private tick(t: number): void {
    const dt = Math.min(0.1, (t - this.last) / 1000);
    this.last = t;
    if (this.running) time.value += dt;
    this.orbit.update();
    this.before();
    this.aim();
    this.bloom.render(night.value);
  }

  /** ลากเมาส์กี่จุดภาพ เท่ากับเลื่อนของที่จุด `at` ไปเท่าไรในฉาก */
  pull(dx: number, dy: number, at: Vector3): Vector3 {
    const { camera } = this;
    const step =
      (2 * camera.position.distanceTo(at) * Math.tan((camera.fov * Math.PI) / 360)) / this.canvas.clientHeight;
    const right = new Vector3().setFromMatrixColumn(camera.matrixWorld, 0).multiplyScalar(dx * step);
    return right.add(new Vector3().setFromMatrixColumn(camera.matrixWorld, 1).multiplyScalar(-dy * step));
  }

  /** วาดเฉพาะจุดภาพใต้เมาส์ด้วยรหัสแทนสี แล้วอ่านกลับว่าเป็นชิ้นไหน เยื่อโปร่งถูกมองทะลุก่อน */
  pick(x: number, y: number, list: readonly Object3D[], paint: (i: number) => Material): Hit | null {
    const box = this.canvas.getBoundingClientRect();
    const meshes = list as (Mesh | InstancedMesh)[];
    const kept = meshes.map((m) => [m.material as Material, m.visible] as const);
    const films = kept.map(([m]) => m.transparent);
    this.camera.setViewOffset(box.width, box.height, Math.floor(x - box.left), Math.floor(y - box.top), 1, 1);
    const back = this.scene.background;
    this.scene.background = null;
    const px = new Uint8Array(4);
    let hit: Hit | null = null;
    for (const film of [false, true]) {
      meshes.forEach((m, i) => {
        m.visible = kept[i]![1] && films[i] === film;
        if (m.visible) m.material = paint(i + 1);
      });
      this.renderer.setRenderTarget(this.spot);
      this.renderer.setClearColor(0, 0);
      this.renderer.clear();
      this.renderer.render(this.scene, this.camera);
      this.renderer.readRenderTargetPixels(this.spot, 0, 0, 1, 1, px);
      const mesh = meshes[px[0]! * 256 + px[1]! - 1];
      if (!mesh) continue;
      hit = { mesh, index: px[2]! * 256 + px[3]! };
      break;
    }
    this.renderer.setRenderTarget(null);
    this.scene.background = back;
    this.camera.clearViewOffset();
    meshes.forEach((m, i) => ([m.material, m.visible] = kept[i]!));
    return hit;
  }

  dispose(): void {
    this.renderer.setAnimationLoop(null);
    this.watch.disconnect();
    this.orbit.dispose();
    this.bloom.dispose();
    this.spot.dispose();
    this.renderer.dispose();
  }
}
