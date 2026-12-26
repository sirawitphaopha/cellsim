import { type InstancedMesh, type Material, Matrix4, Vector3 } from "three";
import type { Atlas, Block } from "../cell/atlas.ts";
import { burst, chosen, core, detail, eye, filmMaterial, pickMaterial, solidMaterial } from "../cell/material.ts";
import type { Skin } from "../cell/skin.ts";
import { expand, type KindData, STRIDE, Swarm } from "../cell/swarm.ts";
import type { ShipPlan } from "../ship/plan.ts";
import type { Entry } from "./catalog.ts";
import type { View } from "./view.ts";

/** ยานดำน้ำทั้งลำ ประกอบจากผังเดียวกับที่ใช้ในโลกขับยาน */
export function ship(plan: ShipPlan): Map<string, Float32Array> {
  const out = new Map<string, number[]>();
  for (const f of plan.fixtures) {
    if (!f.kind || f.link || f.water) continue;
    const k = f.scale ?? 1;
    const wide = f.kind === "ShipSight" ? 0.8 : k;
    out.set(f.kind, [...(out.get(f.kind) ?? []), ...f.at, ...f.turn, wide, k, (f.spin ?? 0) * 1.5, 0, 0]);
  }
  return new Map([...out].map(([k, v]) => [k, Float32Array.from(v)]));
}

/** ชนิดทั้งหมดที่ประกอบเป็นออร์แกเนลล์นี้ กับแถวที่วาง */
export function gather(entry: Entry, atlas: Atlas, places: Float32Array): Map<string, Float32Array> {
  const rows = ([first, count]: Block): Float32Array => places.subarray(first * STRIDE, (first + count) * STRIDE);
  const group = atlas.groups.find((g) => g.id === entry.scope);
  // ลำเดียววางที่จุดศูนย์ ขยายเท่าในโลก
  const one = Float32Array.from([0, 0, 0, 0, 0, 0, 1, atlas.grow, atlas.grow, 0, 0, 0]);
  const parts = group ? group.parts : (atlas.scopes[entry.scope ?? ""] ?? {});
  const out = new Map<string, Float32Array>();
  for (const [kind, block] of Object.entries(parts)) {
    if (entry.only && !entry.only.test(kind)) continue;
    out.set(kind, group ? expand(rows(block), one) : rows(block));
  }
  return out;
}

export interface Picked {
  kind: string;
  /** ลำดับที่ในชนิดเดียวกัน เริ่มที่ 1 */
  number: number;
}

/** คูณระยะเห็นรายละเอียด ตัวเล็กเห็นละเอียดได้ทั้งตัว ตัวใหญ่ต้องซูมเข้าไป */
const SHARP: Record<string, number> = {
  mito: 8,
  lysosome: 6,
  peroxisome: 6,
  centrosome: 4,
  ser: 2.5,
  golgi: 2.5,
  nucleolus: 3,
};

const WIDE = new Set(["cortex", "drive"]);

/** ออร์แกเนลล์ทั้งตัว ถอดออกเป็นเครื่องย่อย แต่ละเครื่องมีหน้าของตัวเอง */
export class Assembly {
  swarm: Swarm;
  readonly middle = new Vector3();
  reach = 1;
  private readonly brushes = new Map<number, Material>();
  private readonly materials = [solidMaterial(), filmMaterial()] as const;
  private readonly hidden = new Set<string>();

  constructor(
    private readonly atlas: Atlas,
    private readonly skins: ReadonlyMap<string, Skin>,
    readonly rows: ReadonlyMap<string, Float32Array>,
    private readonly id: string,
  ) {
    this.swarm = this.build();
    this.measure();
    core.value.copy(this.middle);
    detail.value = SHARP[id] ?? 1.3;
    this.part(0);
    this.choose(null);
  }

  private build(): Swarm {
    const swarm = new Swarm(this.skins, this.materials);
    // ของที่กระจายทั้งเซลล์ต้องเห็นได้แม้ถอยออกมาดูทั้งใบ
    const wide = (d: KindData): KindData => {
      if (!WIDE.has(this.id)) return d;
      return { ...d, ...(d.lowFar && { lowFar: 1e5 }), ...(d.near && { far: 1e5 }) };
    };
    for (const [kind, rows] of this.rows) {
      const data = this.atlas.kinds[kind] ?? {};
      if (!this.hidden.has(kind)) swarm.add(kind, wide(data), rows);
    }
    return swarm;
  }

  private measure(): void {
    const [a, b] = [new Vector3(1e9, 1e9, 1e9), new Vector3(-1e9, -1e9, -1e9)];
    const p = new Vector3();
    for (const [kind, rows] of this.rows) {
      const own = this.skins.get(kind)?.bulk ?? 0;
      for (let i = 0; i < rows.length; i += STRIDE) {
        const r = own * rows[i + 7]! * 0.5;
        p.fromArray(rows, i);
        a.min(p.clone().subScalar(r));
        b.max(p.addScalar(r));
      }
    }
    this.middle.copy(a).add(b).multiplyScalar(0.5);
    this.reach = a.distanceTo(b) / 2;
  }

  get kinds(): { kind: string; count: number; hidden: boolean }[] {
    return [...this.rows].map(([kind, r]) => ({ kind, count: r.length / STRIDE, hidden: this.hidden.has(kind) }));
  }

  part(amount: number): void {
    burst.value = amount * 1.6;
  }

  /** ซ่อนหรือโชว์ชนิด ฉากเก่าถูกแทนที่ */
  show(view: View, hidden: Iterable<string>): void {
    this.hidden.clear();
    for (const k of hidden) this.hidden.add(k);
    view.scene.remove(this.swarm.root);
    this.swarm = this.build();
    view.scene.add(this.swarm.root);
  }

  look(from: Vector3): void {
    const k = 1 + burst.value;
    // กางออกแล้วชิ้นอยู่ไกลขึ้น เทียบกล้องกลับเข้าตำแหน่งเดิมก่อนเลือกก้อน
    this.swarm.look(from.clone().sub(this.middle).divideScalar(k).add(this.middle));
    eye.value.copy(from);
    for (const m of this.swarm.root.children) m.frustumCulled = k === 1;
  }

  choose(at: Vector3 | null): void {
    if (at) chosen.value.copy(at);
    else chosen.value.set(0, 1e6, 0);
  }

  pick(view: View, x: number, y: number): Picked | null {
    const brush = (i: number): Material => {
      let m = this.brushes.get(i);
      if (!m) this.brushes.set(i, (m = pickMaterial(i)));
      return m;
    };
    const hit = view.pick(x, y, this.swarm.root.children, brush);
    if (!hit) return null;
    const mat = new Matrix4();
    (hit.mesh as InstancedMesh).getMatrixAt(hit.index, mat);
    const at = new Vector3().setFromMatrixPosition(mat);
    // ตัวหยาบใช้ร่วมกันได้หลายชนิด หาว่าเป็นของชนิดไหนจากที่อยู่
    let best: Picked | null = null;
    let least = 0.01;
    for (const kind of this.rows.keys()) {
      if (kind !== hit.mesh.name && this.atlas.kinds[kind]?.low !== hit.mesh.name) continue;
      const near = this.swarm.find(kind, at.toArray());
      if (!near) continue;
      const d = at.distanceTo(new Vector3(...near.at));
      if (d < least) [best, least] = [{ kind, number: near.index + 1 }, d];
    }
    this.choose(best ? at : null);
    return best;
  }

  dispose(): void {
    this.part(0);
    this.choose(null);
    this.swarm.root.clear();
  }
}
