import { Box3, Group, InstancedMesh, Mesh, type MeshStandardMaterial, type Object3D, Vector3 } from "three";
import { Energy } from "../wasm/pkg/cell_wasm.js";
import type { Assets } from "./assets.ts";
import { stand } from "./assets.ts";
import type { Column } from "./interior.ts";
import { MitoFlow } from "./mito-flow.ts";
import sites from "./mito-sites.json";

/** ครึ่งความยาวแกนและรัศมีของทรงแคปซูล ตรงกับไฟล์ปั้นใน Blender */
const HALF = 2.5;
const RADIUS = 2.25;
const OPEN = 1.22;
const PLACE = new Vector3(0, -0.4, -0.8);
const YAW = 0.22;

const ease = (t: number): number => {
  const k = Math.min(1, Math.max(0, t));
  return k * k * (3 - 2 * k);
};

/** ไมโทคอนเดรียที่ปั้นจาก Blender หลังคาเลื่อนได้ กังหันหมุนตามแรงดันโปรตอน */
export class MitoView {
  readonly group = new Group();
  readonly core: Column;
  readonly radius = RADIUS;
  readonly energy = new Energy();
  private readonly roofs: { node: Object3D; index: number; side: number }[] = [];
  private readonly rotor: InstancedMesh;
  private readonly flow: MitoFlow;
  private open = false;
  private slide = 0;
  private angle = 0;
  /** จุดของกังหันในพิกัดโลก ใช้หาว่ากดโดนตัวไหน */
  readonly machines: Vector3[] = [];

  constructor(assets: Assets) {
    this.group.position.copy(PLACE);
    this.group.rotation.y = YAW;
    this.group.updateMatrixWorld(true);
    const world = (x: number): Vector3 => new Vector3(x, 0, 0).applyMatrix4(this.group.matrixWorld);
    this.core = { a: world(-HALF), b: world(HALF) };

    const dressed = new Set<MeshStandardMaterial>();
    for (const [name, node] of assets.mito) {
      if (name.startsWith("Synthase")) continue;
      node.traverse((o) => {
        if (!(o instanceof Mesh)) return;
        const m = o.material as MeshStandardMaterial;
        if (dressed.has(m)) return;
        dressed.add(m);
        if (m.name === "concrete") {
          m.map = assets.formwork;
          m.bumpMap = assets.formwork;
          m.bumpScale = 1.6;
        } else if (m.name.startsWith("clay")) {
          m.bumpMap = assets.plaster;
          m.bumpScale = 1.4;
        }
        m.needsUpdate = true;
      });
      const roof = /^Roof_([LR])(\d)$/.exec(name);
      if (roof) this.roofs.push({ node, index: Number(roof[2]), side: roof[1] === "R" ? -1 : 1 });
      this.group.add(node);
    }

    const n = sites.length / 6;
    const part = (name: string): InstancedMesh => {
      const src = assets.mito.get(name) as Mesh;
      const mesh = new InstancedMesh(src.geometry, src.material, n);
      mesh.frustumCulled = false;
      this.group.add(mesh);
      return mesh;
    };
    const head = part("SynthaseHead");
    this.rotor = part("SynthaseRotor");
    for (let i = 0; i < n; i++) {
      stand(head, i, sites, i * 6, 1);
      stand(this.rotor, i, sites, i * 6, 1);
      this.machines.push(
        new Vector3(
          sites[i * 6]! + sites[i * 6 + 3]! * 0.2,
          sites[i * 6 + 1]! + sites[i * 6 + 4]! * 0.2,
          sites[i * 6 + 2]! + sites[i * 6 + 5]! * 0.2,
        ).applyMatrix4(this.group.matrixWorld),
      );
    }
    this.flow = new MitoFlow(assets, sites);
    this.group.add(this.flow.group);
  }

  get isOpen(): boolean {
    return this.open;
  }

  toggle(): boolean {
    this.open = !this.open;
    return this.open;
  }

  feed(what: "oxygen" | "fuel"): void {
    if (what === "oxygen") this.energy.addOxygen();
    else this.energy.addFuel();
    this.flow.feed(what);
  }

  update(dt: number): void {
    const target = this.open ? 1 : 0;
    if (this.slide !== target) {
      const step = matchMedia("(prefers-reduced-motion: reduce)").matches ? 1 : dt / 2.4;
      this.slide = this.open ? Math.min(1, this.slide + step) : Math.max(0, this.slide - step);
      // แผ่นถัดไปเริ่มหลังแผ่นก่อนหน้านิดหนึ่ง เห็นเป็นคลื่นไล่ไปตามแนว
      for (const r of this.roofs) r.node.rotation.x = r.side * OPEN * ease((this.slide - r.index * 0.07) / 0.51);
    }
    const made = this.energy.step(dt);
    const gradient = this.energy.state()[2]!;
    if (gradient > 0.002) {
      this.angle += dt * gradient * 11;
      for (let i = 0; i < this.rotor.count; i++) stand(this.rotor, i, sites, i * 6, 1, this.angle + i * 0.8);
      this.rotor.instanceMatrix.needsUpdate = true;
    }
    this.flow.update(dt, gradient, made);
  }

  /** กล่องครอบทั้งชิ้น ใช้ตรวจว่าโมเดลขนาดตรงกับที่ตั้งไว้ */
  bounds(): Box3 {
    return new Box3().setFromObject(this.group);
  }
}
