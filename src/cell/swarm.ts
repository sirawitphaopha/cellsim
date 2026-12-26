import {
  BufferGeometry,
  Color,
  Group,
  InstancedBufferAttribute,
  InstancedMesh,
  type Material,
  Matrix4,
  Quaternion,
  Sphere,
  Vector3,
} from "three";
import { type Power, powerOf } from "./energy.ts";
import { detail, eye } from "./material.ts";
import type { Skin } from "./skin.ts";

export interface KindData {
  /** ระยะที่เลิกวาดตัวละเอียด ไม่มีคือวาดเสมอ */
  far?: number;
  /** ตัวหยาบที่มาแทนเมื่อไกล */
  low?: string;
  lowFar?: number;
  /** เริ่มวาดเมื่อไกลกว่านี้ */
  near?: number;
  /** สีของตัวหยาบ เมื่อตัวหยาบใช้ร่วมกันหลายชนิด */
  tint?: string;
}

/** จุดสามค่า การหมุนสี่ค่า สเกลขวาง สเกลตามยาว อัตราหมุน ความเร็วสายพาน ระยะสายพาน */
export const STRIDE = 12;
export type Gate = readonly [from: number, to: number];
export const ALWAYS: Gate = [0, 0];

const pos = new Vector3();
const turn = new Quaternion();
const more = new Quaternion();
const size = new Vector3();
const mat = new Matrix4();
const outer = new Matrix4();

export function pose(rows: ArrayLike<number>, i: number, into: Matrix4): Matrix4 {
  pos.fromArray(rows, i);
  turn.fromArray(rows, i + 3);
  size.set(rows[i + 7]!, rows[i + 8]!, rows[i + 7]!);
  return into.compose(pos, turn, size);
}

/** กางชิ้นย่อยของออร์แกเนลล์หนึ่งแบบไปทุกลำที่วางไว้ */
export function expand(parts: Float32Array, spots: Float32Array): Float32Array {
  const out = new Float32Array((parts.length * spots.length) / STRIDE);
  let k = 0;
  for (let s = 0; s < spots.length; s += STRIDE) {
    pose(spots, s, outer);
    const grow = spots[s + 7]!;
    for (let i = 0; i < parts.length; i += STRIDE) {
      pos.fromArray(parts, i).applyMatrix4(outer).toArray(out, k);
      turn
        .fromArray(spots, s + 3)
        .multiply(more.fromArray(parts, i + 3))
        .toArray(out, k + 3);
      out[k + 7] = parts[i + 7]! * grow;
      out[k + 8] = parts[i + 8]! * grow;
      out[k + 9] = parts[i + 9]!;
      out[k + 10] = parts[i + 10]! * grow;
      out[k + 11] = parts[i + 11]! * grow;
      k += STRIDE;
    }
  }
  return out;
}

/** สร้างชุดชิ้นซ้ำหนึ่งชนิด `list` คือตำแหน่งเริ่มของแถวที่ใช้ */
export function stamp(
  name: string,
  s: Skin,
  rows: ArrayLike<number>,
  list: readonly number[],
  gate: Gate,
  [solid, film]: readonly [Material, Material],
  tint?: (row: number) => Color,
  power: (row: number) => Power | undefined = () => powerOf(name),
): InstancedMesh[] {
  const drive = new Float32Array(list.length * 3);
  const gates = new Float32Array(list.length * 4);
  list.forEach((i, n) => {
    drive.set([rows[i + 9]!, rows[i + 10]!, rows[i + 11]!], n * 3);
    const e = power(i);
    gates.set([gate[0], gate[1], e?.level ?? 0, e?.hue ?? 0], n * 4);
  });
  const [a, b] = [new InstancedBufferAttribute(drive, 3), new InstancedBufferAttribute(gates, 4)];
  const out: InstancedMesh[] = [];
  for (const [part, material] of [
    [s.solid, solid],
    [s.film, film],
  ] as const) {
    if (!part) continue;
    const g = new BufferGeometry();
    g.setIndex(part.index);
    for (const [k, v] of Object.entries(part.attributes)) g.setAttribute(k, v);
    g.setAttribute("drive", a);
    g.setAttribute("gate", b);
    g.boundingSphere = new Sphere(new Vector3(), s.reach);
    const mesh = new InstancedMesh(g, material, list.length);
    let ride = 0;
    list.forEach((i, n) => {
      mesh.setMatrixAt(n, pose(rows, i, mat));
      ride = Math.max(ride, rows[i + 11]!);
      if (tint) mesh.setColorAt(n, tint(i));
    });
    mesh.computeBoundingSphere();
    // ของบนสายพานเคลื่อนออกไปได้ไกลสุดเท่านี้
    if (mesh.boundingSphere) mesh.boundingSphere.radius += ride;
    mesh.matrixAutoUpdate = false;
    mesh.name = name;
    out.push(mesh);
  }
  return out;
}

/** กลุ่มชิ้นที่อยู่ใกล้กัน เปิดปิดพร้อมกัน */
interface Chunk {
  /** กล่องที่คลุมทั้งก้อน มุมต่ำสามค่า มุมสูงสามค่า */
  box: [number, number, number, number, number, number];
  far: number;
  /** ระยะของตัวละเอียดหดตามแรงเครื่อง ตัวหยาบไม่หด */
  fine: boolean;
  make: () => InstancedMesh[];
  made: InstancedMesh[] | null;
  on: boolean;
}

/** ชิ้นที่มีที่อยู่ประจำ แบ่งเป็นก้อนตามที่อยู่ ใกล้วาดตัวละเอียด ไกลออกไปวาดตัวหยาบ ไกลกว่านั้นไม่วาด
 *  ก้อนถูกสร้างเมื่อเข้าใกล้ครั้งแรก หน้าจึงเปิดเร็ว */
export class Swarm {
  readonly root = new Group();
  private readonly chunks: Chunk[] = [];
  private readonly rows = new Map<string, Float32Array[]>();

  constructor(
    readonly skins: ReadonlyMap<string, Skin>,
    readonly materials: readonly [Material, Material],
  ) {
    this.root.matrixAutoUpdate = false;
  }

  /** จำนวนก้อนทั้งหมดกับที่กำลังวาด */
  get load(): { chunks: number; shown: number } {
    return { chunks: this.chunks.length, shown: this.root.children.length };
  }

  skin(name: string): Skin {
    const s = this.skins.get(name);
    if (!s) throw new Error(`ไม่มีชิ้น ${name} ในโฟลเดอร์โมเดล`);
    return s;
  }

  add(name: string, data: KindData, rows: Float32Array): void {
    this.rows.set(name, [...(this.rows.get(name) ?? []), rows]);
    const far = data.far ?? 0;
    let wide = 0;
    for (let i = 7; i < rows.length; i += STRIDE) wide = Math.max(wide, rows[i]!, rows[i + 1]!);
    const reach = this.skin(name).reach * wide;
    // การ์ดจอสลับหยาบกับละเอียดเป็นรายชิ้นที่ระยะนี้ ก้อนของสองแบบจึงแบ่งขนาดต่างกันได้
    const edge = far ? far + reach : 0;
    const gate: Gate = far ? [data.near ? -data.near : 0, data.near ? -edge : edge] : ALWAYS;
    for (const list of split(rows, STRIDE, far ? Math.max(10, far * 0.7) : 0))
      this.chunk(rows, list, reach, far || Infinity, !data.near, () =>
        stamp(name, this.skin(name), rows, list, gate, this.materials),
      );
    const { low, lowFar } = data;
    if (!low || !lowFar) return;
    const tint = data.tint ? new Color(data.tint) : null;
    const beyond: Gate = [edge, -(lowFar + reach)];
    for (const list of split(rows, STRIDE, Math.max(30, lowFar * 0.35)))
      this.chunk(rows, list, reach, lowFar, false, () =>
        stamp(low, this.skin(low), rows, list, beyond, this.materials, tint ? () => tint : undefined, () =>
          powerOf(name),
        ),
      );
  }

  /** ชิ้นชนิดนี้ที่ใกล้จุด `to` ที่สุด ที่อยู่ ทิศด้านบน และลำดับที่ในชนิดเดียวกัน */
  find(name: string, to: ArrayLike<number>): { at: number[]; up: number[]; index: number } | null {
    let best: { at: number[]; up: number[]; index: number } | null = null;
    let least = Infinity;
    let base = 0;
    for (const rows of this.rows.get(name) ?? []) {
      for (let i = 0; i < rows.length; i += STRIDE) {
        const d = Math.hypot(rows[i]! - to[0]!, rows[i + 1]! - to[1]!, rows[i + 2]! - to[2]!);
        if (d >= least) continue;
        least = d;
        const up = new Vector3(0, 1, 0).applyQuaternion(turn.fromArray(rows, i + 3));
        best = { at: [...rows.subarray(i, i + 3)], up: up.toArray(), index: base + i / STRIDE };
      }
      base += rows.length / STRIDE;
    }
    return best;
  }

  private chunk(
    rows: Float32Array,
    list: number[],
    reach: number,
    far: number,
    fine: boolean,
    make: () => InstancedMesh[],
  ): void {
    const box: Chunk["box"] = [Infinity, Infinity, Infinity, -Infinity, -Infinity, -Infinity];
    for (const i of list) {
      const grow = reach + rows[i + 11]!;
      for (const k of [0, 1, 2] as const) {
        box[k] = Math.min(box[k], rows[i + k]! - grow);
        box[(k + 3) as 3 | 4 | 5] = Math.max(box[(k + 3) as 3 | 4 | 5], rows[i + k]! + grow);
      }
    }
    this.chunks.push({ box, far, fine, make, made: null, on: false });
  }

  /** เลือกก้อนที่ต้องวาดตามระยะจากตา */
  look(from: Vector3): void {
    eye.value.copy(from);
    for (const c of this.chunks) {
      const [x0, y0, z0, x1, y1, z1] = c.box;
      const d = Math.hypot(
        Math.max(x0 - from.x, 0, from.x - x1),
        Math.max(y0 - from.y, 0, from.y - y1),
        Math.max(z0 - from.z, 0, from.z - z1),
      );
      const on = d < (c.fine ? c.far * detail.value : c.far);
      if (on === c.on) continue;
      c.on = on;
      c.made ??= c.make();
      if (on) this.root.add(...c.made);
      else this.root.remove(...c.made);
    }
  }
}

/** แบ่งแถวตามช่องลูกบาศก์ ช่องกว้างศูนย์คือแยกตัวละก้อน */
export function split(rows: Float32Array, step: number, cell: number): Iterable<number[]> {
  const cells = new Map<string, number[]>();
  for (let i = 0; i < rows.length; i += step) {
    const key = cell
      ? `${Math.floor(rows[i]! / cell)},${Math.floor(rows[i + 1]! / cell)},${Math.floor(rows[i + 2]! / cell)}`
      : `${i}`;
    const list = cells.get(key);
    if (list) list.push(i);
    else cells.set(key, [i]);
  }
  return cells.values();
}
