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
import { detail, eye } from "./material.ts";
import type { Skin } from "./skin.ts";

export interface KindData {
  /** ระยะที่เลิกวาดตัวละเอียด ไม่มีคือวาดเสมอ */
  far?: number;
  /** ตัวหยาบที่มาแทนเมื่อไกล */
  low?: string;
  /** สีของตัวหยาบ เมื่อตัวหยาบใช้ร่วมกันหลายชนิด */
  tint?: string;
  lowFar?: number;
}

/** ช่วงระยะที่ไม่มีปลาย */
const FOREVER = 1e6;

/** จุดสามค่า การหมุนสี่ค่า สเกลขวาง สเกลตามยาว อัตราหมุน */
export const STRIDE = 10;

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

const pos = new Vector3();
const turn = new Quaternion();
const size = new Vector3();
const mat = new Matrix4();
const outer = new Matrix4();

function pose(rows: Float32Array, i: number, into: Matrix4): Matrix4 {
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
    const [ox, oy, oz, ow] = [spots[s + 3]!, spots[s + 4]!, spots[s + 5]!, spots[s + 6]!];
    for (let i = 0; i < parts.length; i += STRIDE) {
      pos.fromArray(parts, i).applyMatrix4(outer).toArray(out, k);
      turn
        .set(ox, oy, oz, ow)
        .multiply(new Quaternion().fromArray(parts, i + 3))
        .toArray(out, k + 3);
      out.set(parts.subarray(i + 7, i + STRIDE), k + 7);
      k += STRIDE;
    }
  }
  return out;
}

/** ชิ้นซ้ำจำนวนมาก แบ่งเป็นก้อนตามที่อยู่ ก้อนใกล้วาดตัวละเอียด ไกลออกไปวาดตัวหยาบ ไกลกว่านั้นไม่วาด
 *  ก้อนถูกสร้างเมื่อเข้าใกล้ครั้งแรก หน้าจึงเปิดเร็ว */
export class Swarm {
  readonly root = new Group();
  private readonly chunks: Chunk[] = [];
  private readonly rows = new Map<string, Float32Array>();

  constructor(
    private readonly skins: ReadonlyMap<string, Skin>,
    private readonly solid: Material,
    private readonly film: Material,
  ) {
    this.root.matrixAutoUpdate = false;
  }

  /** จำนวนก้อนทั้งหมดกับที่กำลังวาด */
  get load(): { chunks: number; shown: number } {
    return { chunks: this.chunks.length, shown: this.root.children.length };
  }

  add(name: string, data: KindData, rows: Float32Array): void {
    const far = data.far ?? 0;
    const reach = this.reach(name);
    // การ์ดจอสลับหยาบกับละเอียดเป็นรายชิ้นที่ระยะนี้ ก้อนของสองแบบจึงแบ่งขนาดต่างกันได้
    const gate = far ? far + reach : 0;
    const beyond = [gate, FOREVER] as const;
    for (const list of split(rows, STRIDE, far ? Math.max(3, far * 0.7) : 0))
      this.chunk(rows, list, reach, far || Infinity, true, () => this.meshes(name, rows, list, [0, gate]));
    const { low, lowFar } = data;
    const tint = data.tint ? new Color(data.tint) : null;
    this.rows.set(name, rows);
    if (!low || !lowFar) return;
    for (const list of split(rows, STRIDE, Math.max(8, lowFar * 0.3)))
      this.chunk(rows, list, reach, lowFar, false, () => {
        const made = this.meshes(low, rows, list, beyond);
        if (tint) for (const m of made) list.forEach((_, n) => m.setColorAt(n, tint));
        return made;
      });
  }

  /** เครื่องลอยในไซโทซอล ช่องที่สิบเอ็ดของแต่ละแถวคือชนิด
   *  ใกล้เห็นเครื่องเต็มตัว ระยะกลางเป็นเฟืองมีเพลา ไกลเป็นล้อเล็ก สีตามชนิดเดิมทุกระยะ */
  addCrowd(kinds: string[], rows: Float32Array): void {
    const step = STRIDE + 1;
    const [near, mid, far] = [3.4, 9, 14];
    const tint = ["#d9a24a", "#d98052", "#5fb0a6", "#b7c2c8", "#d4707f"].map((c) => new Color(c));
    for (const list of split(rows, step, 3))
      this.chunk(rows, list, 0.2, near, true, () =>
        kinds.flatMap((name, k) => {
          const own = list.filter((i) => rows[i + STRIDE] === k);
          return own.length ? this.meshes(name, rows, own, [0, near]) : [];
        }),
      );
    for (const [name, from, to, cell] of [
      ["CrowdMid", near, mid, 5],
      ["CrowdLow", mid, FOREVER, 8],
    ] as const)
      for (const list of split(rows, step, cell))
        this.chunk(rows, list, 0.2, Math.min(to, far), to === mid, () => {
          const made = this.meshes(name, rows, list, [from, to]);
          for (const m of made) list.forEach((i, n) => m.setColorAt(n, tint[rows[i + STRIDE]! % tint.length]!));
          return made;
        });
  }

  /** ที่อยู่กับทิศด้านบนของชิ้นชนิดนี้ที่ใกล้จุด `to` ที่สุด ใช้ตอนตรวจงาน */
  find(name: string, to: number[]): { at: number[]; up: number[] } | null {
    const rows = this.rows.get(name);
    if (!rows) return null;
    let best = 0;
    let least = Infinity;
    for (let i = 0; i < rows.length; i += STRIDE) {
      const d = Math.hypot(rows[i]! - to[0]!, rows[i + 1]! - to[1]!, rows[i + 2]! - to[2]!);
      if (d < least) [least, best] = [d, i];
    }
    const up = new Vector3(0, 1, 0).applyQuaternion(turn.fromArray(rows, best + 3));
    return { at: [...rows.subarray(best, best + 3)], up: up.toArray() };
  }

  /** สามเหลี่ยมที่กำลังวาดแยกตามชนิด ใช้ตอนตรวจงาน */
  weigh(): Record<string, number> {
    const out: Record<string, number> = {};
    for (const m of this.root.children as InstancedMesh[])
      out[m.name] = (out[m.name] ?? 0) + ((m.geometry.index?.count ?? 0) / 3) * m.count;
    return out;
  }

  private reach(name: string): number {
    const s = this.skins.get(name);
    if (!s) throw new Error(`ไม่มีชิ้น ${name} ในไฟล์โมเดล`);
    return s.reach;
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
      const grow = reach * Math.max(rows[i + 7]!, rows[i + 8]!);
      for (const k of [0, 1, 2] as const) {
        box[k] = Math.min(box[k], rows[i + k]! - grow);
        box[(k + 3) as 3 | 4 | 5] = Math.max(box[(k + 3) as 3 | 4 | 5], rows[i + k]! + grow);
      }
    }
    this.chunks.push({ box, far, fine, make, made: null, on: false });
  }

  private meshes(name: string, rows: Float32Array, list: number[], gate: readonly [number, number]): InstancedMesh[] {
    const s = this.skins.get(name);
    if (!s) throw new Error(`ไม่มีชิ้น ${name} ในไฟล์โมเดล`);
    const spin = new InstancedBufferAttribute(new Float32Array(list.map((i) => rows[i + 9]!)), 1);
    const gates = new InstancedBufferAttribute(new Float32Array(list.flatMap(() => gate)), 2);
    const out: InstancedMesh[] = [];
    for (const [part, material] of [
      [s.solid, this.solid],
      [s.film, this.film],
    ] as const) {
      if (!part) continue;
      const g = new BufferGeometry();
      g.setIndex(part.index);
      for (const [k, a] of Object.entries(part.attributes)) g.setAttribute(k, a);
      g.setAttribute("spin", spin);
      g.setAttribute("gate", gates);
      g.boundingSphere = new Sphere(new Vector3(), s.reach);
      const mesh = new InstancedMesh(g, material, list.length);
      list.forEach((i, n) => mesh.setMatrixAt(n, pose(rows, i, mat)));
      mesh.computeBoundingSphere();
      mesh.matrixAutoUpdate = false;
      mesh.name = name;
      out.push(mesh);
    }
    return out;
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
function split(rows: Float32Array, step: number, cell: number): Iterable<number[]> {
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
