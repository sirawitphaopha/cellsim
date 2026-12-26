import { Color, Group, type InstancedMesh, type Vector3 } from "three";
import { type Power, powerOf } from "../cell/energy.ts";
import { detail } from "../cell/material.ts";
import { type Gate, STRIDE, stamp, type Swarm } from "../cell/swarm.ts";
import { Crowd } from "../wasm/pkg/cell_wasm.js";

export interface CrowdKind {
  kind: string;
  share: number;
  scale: number;
  /** ตัวระยะกลาง */
  mid: string;
  tint: string;
}

export interface CrowdWorld {
  wall: number;
  edge: number;
  nucleus: number[];
  solids: number[];
  crowd: Record<"inside" | "outside" | "nucleus", CrowdKind[]>;
}

const CELL = 11;
/** ต่อลูกบาศก์เมตร ในเซลล์ นอกเซลล์ ในนิวเคลียส ข้างนอกมีแต่โมเลกุลเล็กจึงต้องโปรยถี่กว่า */
const DENSITY = [0.055, 0.32, 0.034];
const [NEAR, MID, FAR] = [10, 26, 62];
/** โมเลกุลเล็กกว่านี้มองไกลไม่เห็น เลิกวาดเร็วกว่า */
const SMALL = 0.2;
const [NEAR_SMALL, MID_SMALL] = [5, 13];
/** สร้างช่องใหม่ได้กี่ช่องต่อเฟรม ยานวิ่งเร็วจึงไม่สะดุด */
const BUDGET = 10;
const ROW = STRIDE + 1;

interface Cell {
  at: [number, number, number];
  rows: Float32Array;
  mid: InstancedMesh[] | null;
  near: InstancedMesh[] | null;
  low: InstancedMesh[];
}

/** ของที่ลอยรอบยาน สร้างเมื่อเข้าใกล้ ทิ้งเมื่อไกล ช่องเดิมกลับมาได้ของเดิม */
export class Stream {
  readonly root = new Group();
  private readonly cells = new Map<string, Cell>();
  private readonly source: Crowd;
  private readonly kinds: (CrowdKind & { color: Color; small: boolean })[];
  private readonly order: [number, number, number][] = [];

  constructor(
    private readonly swarm: Swarm,
    world: CrowdWorld,
  ) {
    const { inside, outside, nucleus } = world.crowd;
    this.kinds = [...inside, ...outside, ...nucleus].map((k) => ({
      ...k,
      color: new Color(k.tint),
      small: swarm.skin(k.kind).bulk * k.scale < SMALL,
    }));
    const shares = (list: CrowdKind[]): Float32Array => Float32Array.from(list, (k) => k.share);
    this.source = new Crowd(
      Float32Array.from([world.wall, world.edge, ...world.nucleus, ...DENSITY]),
      Float32Array.from(world.solids),
      shares(inside),
      shares(outside),
      shares(nucleus),
    );
    const n = Math.ceil(FAR / CELL);
    for (let x = -n; x <= n; x++)
      for (let y = -n; y <= n; y++)
        for (let z = -n; z <= n; z++) if (Math.hypot(x, y, z) * CELL < FAR + CELL * 0.5) this.order.push([x, y, z]);
    // ใกล้ก่อนไกล
    this.order.sort((a, b) => Math.hypot(...a) - Math.hypot(...b));
  }

  /** จำนวนช่องกับจำนวนตัวที่มีอยู่ตอนนี้ */
  get load(): { cells: number; drifting: number } {
    let n = 0;
    for (const c of this.cells.values()) n += c.rows.length / ROW;
    return { cells: this.cells.size, drifting: n };
  }

  private stamp(name: string, rows: Float32Array, list: number[], gate: Gate, colored: boolean): InstancedMesh[] {
    const tint = colored ? (i: number): Color => this.kinds[rows[i + STRIDE]!]!.color : undefined;
    // ไกลออกไปเหลือ ATP สว่างเป็นดาวดวงเล็ก เครื่องอื่นหรี่ลง ความมืดจึงยังมืด
    const far = name === "CrowdLow";
    const power = (i: number): Power | undefined => {
      const { kind } = this.kinds[rows[i + STRIDE]!]!;
      const e = powerOf(kind);
      return e && far ? { ...e, level: e.level * (kind === "Atp" ? 1.6 : 0.3) } : e;
    };
    return stamp(name, this.swarm.skin(name), rows, list, gate, this.swarm.materials, tint, power);
  }

  private make(at: [number, number, number]): Cell {
    const rows = this.source.cell(...at, CELL);
    const list: number[] = [];
    for (let i = 0; i < rows.length; i += ROW) {
      const { scale, small } = this.kinds[rows[i + STRIDE]!]!;
      rows[i + 7]! *= scale;
      rows[i + 8]! *= scale;
      if (!small) list.push(i);
    }
    const low = list.length ? this.stamp("CrowdLow", this.shrink(rows, "CrowdLow"), list, [MID, FAR], true) : [];
    return { at, rows, low, mid: null, near: null };
  }

  /** ตัวหยาบที่ใช้ร่วมกันต้องโตเท่าตัวจริงของแต่ละชนิด */
  private shrink(rows: Float32Array, name: string): Float32Array {
    const out = rows.slice();
    const own = this.swarm.skin(name).bulk;
    for (let i = 0; i < out.length; i += ROW) {
      const k = (this.swarm.skin(this.kinds[out[i + STRIDE]!]!.kind).bulk / own) * 0.9;
      out[i + 7]! *= k;
      out[i + 8]! *= k;
    }
    return out;
  }

  /** ตัวละเอียดแยกตามชนิด */
  private group(
    c: Cell,
    pick: (k: CrowdKind) => string,
    [big, little]: readonly [Gate, Gate],
    colored: (name: string) => boolean,
  ): InstancedMesh[] {
    const by = new Map<string, number[]>();
    const tiny = new Set(this.kinds.filter((k) => k.small).map(pick));
    for (let i = 0; i < c.rows.length; i += ROW) {
      const name = pick(this.kinds[c.rows[i + STRIDE]!]!);
      const list = by.get(name);
      if (list) list.push(i);
      else by.set(name, [i]);
    }
    return [...by].flatMap(([name, list]) =>
      this.stamp(
        name,
        name === "CrowdMid" ? this.shrink(c.rows, name) : c.rows,
        list,
        tiny.has(name) ? little : big,
        colored(name),
      ),
    );
  }

  private toggle(on: boolean, list: InstancedMesh[]): void {
    if (!list.length || (list[0]!.parent === this.root) === on) return;
    if (on) this.root.add(...list);
    else this.root.remove(...list);
  }

  look(from: Vector3, budget = BUDGET): void {
    const home = [from.x, from.y, from.z].map((v) => Math.floor(v / CELL)) as [number, number, number];
    const k = detail.value;
    let left = budget;
    for (const [dx, dy, dz] of this.order) {
      if (!left) break;
      const at: [number, number, number] = [home[0] + dx, home[1] + dy, home[2] + dz];
      const key = at.join();
      if (this.cells.has(key)) continue;
      this.cells.set(key, this.make(at));
      left--;
    }
    for (const [key, c] of this.cells) {
      const gap = (i: 0 | 1 | 2, v: number): number => Math.max(c.at[i] * CELL - v, 0, v - (c.at[i] + 1) * CELL);
      const d = Math.hypot(gap(0, from.x), gap(1, from.y), gap(2, from.z));
      if (d > FAR + CELL * 1.6) {
        for (const list of [c.low, c.mid, c.near]) {
          if (!list) continue;
          this.root.remove(...list);
          for (const m of list) m.dispose();
        }
        this.cells.delete(key);
        continue;
      }
      if (d < MID * k)
        c.mid ??= this.group(
          c,
          (k) => k.mid,
          [
            [NEAR, MID],
            [NEAR_SMALL, MID_SMALL],
          ],
          (n) => n === "CrowdMid",
        );
      if (d < NEAR * k)
        c.near ??= this.group(
          c,
          (k) => k.kind,
          [
            [0, NEAR],
            [0, NEAR_SMALL],
          ],
          () => false,
        );
      this.toggle(d < FAR * k, c.low);
      if (c.mid) this.toggle(d < MID * k, c.mid);
      if (c.near) this.toggle(d < NEAR * k, c.near);
    }
  }

  dispose(): void {
    this.source.free();
  }
}
