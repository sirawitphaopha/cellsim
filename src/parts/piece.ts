import { DataTexture, FloatType, Group, type Material, Mesh, RGBAFormat, Vector3 } from "three";
import type { Names } from "../cell/atlas.ts";
import { partMaterials, pickMaterial } from "../cell/material.ts";
import type { Skin } from "../cell/skin.ts";
import type { View } from "./view.ts";

const WIDE = 128;

/** ชิ้นเดี่ยวหนึ่งแบบ ถอดได้ถึงน็อตทุกตัว ตำแหน่งกับสถานะของแต่ละชิ้นอยู่ในภาพข้อมูลที่การ์ดจออ่าน */
export class Piece {
  readonly root = new Group();
  readonly count: number;
  private readonly data: Float32Array;
  private readonly table: DataTexture;
  /** จุดกลางของแต่ละชิ้น นับจากจุดกลางของทั้งตัว */
  private readonly heart: Float32Array;
  private readonly moved: Float32Array;
  private readonly state: Int8Array;
  private readonly uniforms: { uParts: { value: DataTexture }; uWide: { value: number } };
  private readonly brushes = new Map<number, Material>();
  private spread = 0;
  /** ขยายให้พอดีฉาก */
  readonly zoom: number;
  readonly size = new Vector3();

  constructor(
    skin: Skin,
    readonly names: Names[string],
  ) {
    this.count = names.index.length;
    const rows = Math.ceil(this.count / WIDE);
    this.data = new Float32Array(WIDE * rows * 4);
    this.table = new DataTexture(this.data, WIDE, rows, RGBAFormat, FloatType);
    this.moved = new Float32Array(this.count * 3);
    this.state = new Int8Array(this.count);
    this.uniforms = { uParts: { value: this.table }, uWide: { value: WIDE } };
    const [heart, middle, reach] = this.measure(skin);
    this.heart = heart;
    this.zoom = 1 / reach;
    const [solid, film] = partMaterials(this.uniforms.uParts, this.uniforms.uWide);
    for (const [g, m] of [
      [skin.solid, solid],
      [skin.film, film],
    ] as const) {
      if (!g) continue;
      const mesh = new Mesh(g, m);
      mesh.frustumCulled = false;
      this.root.add(mesh);
    }
    this.root.scale.setScalar(this.zoom);
    this.root.position.copy(middle).multiplyScalar(-this.zoom);
    this.flush();
  }

  private measure(skin: Skin): [Float32Array, Vector3, number] {
    const [low, high] = [new Float32Array(this.count * 3).fill(1e9), new Float32Array(this.count * 3).fill(-1e9)];
    const [a, b] = [new Vector3(1e9, 1e9, 1e9), new Vector3(-1e9, -1e9, -1e9)];
    const p = new Vector3();
    for (const g of [skin.solid, skin.film]) {
      if (!g) continue;
      const [at, id] = [g.getAttribute("position"), g.getAttribute("part")];
      for (let i = 0; i < at.count; i++) {
        p.fromBufferAttribute(at, i);
        a.min(p);
        b.max(p);
        const k = id.getX(i) * 3;
        for (const c of [0, 1, 2]) {
          const v = p.getComponent(c);
          if (v < low[k + c]!) low[k + c] = v;
          if (v > high[k + c]!) high[k + c] = v;
        }
      }
    }
    this.size.copy(b).sub(a);
    const middle = a.clone().add(b).multiplyScalar(0.5);
    const heart = low.map((v, i) => (v + high[i]!) / 2 - middle.getComponent(i % 3));
    return [heart, middle, a.distanceTo(b) / 2 || 1];
  }

  private flush(): void {
    for (let i = 0; i < this.count; i++) {
      for (const c of [0, 1, 2]) this.data[i * 4 + c] = this.heart[i * 3 + c]! * this.spread + this.moved[i * 3 + c]!;
      this.data[i * 4 + 3] = this.state[i]!;
    }
    this.table.needsUpdate = true;
  }

  /** แยกทุกชิ้นออกจากกัน 0 คือประกอบอยู่ */
  part(amount: number): void {
    this.spread = amount * 2;
    this.flush();
  }

  /** ชิ้นที่ชื่อและวัสดุเดียวกัน */
  kin(i: number): number[] {
    const word = this.names.index[i];
    return this.names.index.flatMap((w, k) => (w === word ? [k] : []));
  }

  select(list: readonly number[]): void {
    for (let i = 0; i < this.count; i++) if (this.state[i]! > 0) this.state[i] = 0;
    for (const i of list) if (this.state[i]! >= 0) this.state[i] = 1;
    this.flush();
  }

  hide(list: readonly number[]): void {
    for (const i of list) this.state[i] = -1;
    this.flush();
  }

  only(list: readonly number[]): void {
    const keep = new Set(list);
    for (let i = 0; i < this.count; i++) this.state[i] = keep.has(i) ? 1 : -1;
    this.flush();
  }

  restore(): void {
    this.state.fill(0);
    this.moved.fill(0);
    this.flush();
  }

  /** จำนวนชิ้นที่ยังเห็นอยู่ */
  get seen(): number {
    return this.state.reduce((n, s) => n + (s >= 0 ? 1 : 0), 0);
  }

  /** ที่อยู่ของชิ้นในฉากตอนนี้ */
  where(i: number): Vector3 {
    return new Vector3(...[0, 1, 2].map((c) => (this.heart[i * 3 + c]! + this.data[i * 4 + c]!) * this.zoom));
  }

  /** ดึงชิ้นที่เลือกออกไปตามระยะในฉาก */
  drag(list: readonly number[], by: Vector3): void {
    for (const i of list) for (const c of [0, 1, 2]) this.moved[i * 3 + c]! += by.getComponent(c) / this.zoom;
    this.flush();
  }

  pick(view: View, x: number, y: number): number | null {
    const brush = (i: number): Material => {
      let m = this.brushes.get(i);
      if (!m) this.brushes.set(i, (m = pickMaterial(i, this.uniforms)));
      return m;
    };
    return view.pick(x, y, this.root.children, brush)?.index ?? null;
  }

  dispose(): void {
    this.table.dispose();
    this.root.clear();
  }
}
