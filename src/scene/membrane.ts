import {
  type BufferGeometry,
  Color,
  DoubleSide,
  Group,
  InstancedMesh,
  Mesh,
  MeshLambertMaterial,
  Vector3,
} from "three";
import { Membrane as RustMembrane } from "../wasm/pkg/cell_wasm.js";
import { type Assets, stand, toGeometry } from "./assets.ts";
import { makeFluid } from "./fluid.ts";

export const RADIUS = 10;
export const GATE = new Vector3(0.35, 0.12, 1).normalize();

/** จำนวนฟอสโฟลิพิดต่อชั้น และรัศมีหัว */
const COUNT = 15000;
const HEAD = 0.158;
const CHUNKS = 90;
/** แผ่นรองอยู่ใต้ไขมันชั้นใน มองจากข้างนอกจึงเห็นครบสองชั้นแต่ไม่เห็นข้างในเซลล์ */
const BEHIND = 1.22;
const MIDDLE = 0.48;
/** มองไกลไม่ได้วาดไขมันชั้นใน แผ่นรองจึงเลื่อนขึ้นมาปิดร่อง ไม่ให้เห็นก้านตัวรับลอยอยู่ข้างใต้ */
const SHALLOW = 0.12;
const FAR_AWAY = 17;

const OUTER_TINT = ["#ffdcc0", "#f2a48f"] as const;
const INNER_TINT = ["#ffe6c8", "#f3b697"] as const;

/** ไล่สีเป็นหย่อมกว้างตามตำแหน่ง ไขมันต่างชนิดในเยื่อหุ้มจริงก็รวมกันเป็นหย่อม */
function tint(mesh: InstancedMesh, dirs: Float32Array, range: readonly [string, string]): void {
  const [from, to] = [new Color(range[0]), new Color(range[1])];
  const c = new Color();
  for (let i = 0; i < mesh.count; i++) {
    const [x, y, z] = [dirs[i * 3]!, dirs[i * 3 + 1]!, dirs[i * 3 + 2]!];
    const patch =
      Math.sin(x * 5.1 + Math.sin(y * 4.3) * 1.4) * Math.sin(y * 4.7 + Math.sin(z * 5.2)) * Math.cos(z * 4.4 + x * 2);
    const speck = ((i * 7919) % 101) / 101;
    mesh.setColorAt(i, c.lerpColors(from, to, Math.min(1, Math.max(0, 0.4 + patch * 0.5 + (speck - 0.5) * 0.3))));
  }
}

/** แบ่งผิวเซลล์เป็นแผ่นเล็ก แผ่นที่มองไม่เห็นหรืออยู่ไกลจะได้ลดงานวาด */
function chunks(dirs: Float32Array): Float32Array[] {
  const centers: Vector3[] = [];
  for (let i = 0; i < CHUNKS; i++) {
    const y = 1 - (2 * (i + 0.5)) / CHUNKS;
    const a = i * 2.399963;
    const r = Math.sqrt(1 - y * y);
    centers.push(new Vector3(r * Math.cos(a), y, r * Math.sin(a)));
  }
  const bins: number[][] = centers.map(() => []);
  const d = new Vector3();
  for (let i = 0; i < dirs.length; i += 3) {
    d.set(dirs[i]!, dirs[i + 1]!, dirs[i + 2]!);
    let best = 0;
    for (let k = 1; k < CHUNKS; k++) if (centers[k]!.dot(d) > centers[best]!.dot(d)) best = k;
    bins[best]!.push(d.x, d.y, d.z);
  }
  return bins.filter((b) => b.length).map((b) => new Float32Array(b));
}

/** ไขมันสองชั้นของแผ่นหนึ่ง ใช้ทิศชุดเดียวกัน ขาจึงหันเข้าหากันพอดี */
interface Tile extends Moving {
  center: Vector3;
  reach: number;
}

interface Moving {
  dirs: Float32Array;
  outer: InstancedMesh;
  inner: InstancedMesh;
}

/** ที่ว่างในเยื่อหุ้มที่โปรตีนยืนอยู่ */
export interface Hole {
  at: Vector3;
  radius: number;
}

export class MembraneView {
  readonly group = new Group();
  readonly rust = new RustMembrane(GATE.x, GATE.y, GATE.z);
  private readonly shapes: { near: BufferGeometry; mid: BufferGeometry; far: BufferGeometry };
  // ผิวแก้วคิดแสงสะท้อนเองใน fluid.ts แล้ว ใช้วัสดุแบบเบาพอ มีหัวไขมันเต็มจอเครื่องจึงไม่หน่วง
  private readonly skin = new MeshLambertMaterial({ vertexColors: true });
  private readonly lining = new MeshLambertMaterial({ vertexColors: true });
  private readonly tiles: Tile[] = [];
  /** ไขมันรอบประตู และไขมันที่กลายเป็นถุง */
  private readonly rim: Moving;
  private readonly bag: Moving;
  private readonly sheet: Mesh<BufferGeometry, MeshLambertMaterial>;
  private readonly thickness = RustMembrane.thickness();
  private inset = BEHIND;
  private inside = false;
  /** หัวไหนอยู่ตรงที่ของโปรตีน ไม่ต้องวาด */
  private readonly blocked = new Map<Float32Array, Uint8Array>();
  /** กำลังเว้าเป็นถุง ต้องวาดละเอียดครบสองชั้น */
  busy = false;

  constructor(assets: Assets) {
    const shape = (name: string): BufferGeometry => (assets.surface.get(name) as Mesh).geometry;
    this.shapes = { near: shape("Lipid"), mid: shape("LipidMid"), far: shape("LipidFar") };
    makeFluid(this.skin, { glass: true, lipid: true });
    makeFluid(this.lining, { glass: true, lipid: true });

    for (const dirs of chunks(this.rust.heads(COUNT, false))) {
      const outer = this.lay(dirs, 1);
      const inner = this.lay(dirs, -1);
      outer.computeBoundingSphere();
      const ball = outer.boundingSphere!;
      // เผื่อระยะที่ไขมันไหลและยกตัว แล้วให้ตัววาดข้ามแผ่นที่อยู่นอกจอเอง
      const loose = ball.clone();
      loose.radius += 1.9;
      outer.boundingSphere = inner.boundingSphere = loose;
      outer.frustumCulled = inner.frustumCulled = true;
      this.tiles.push({ dirs, outer, inner, center: ball.center.clone(), reach: ball.radius });
    }
    const patch = RustMembrane.patch();
    const [inPit, around]: [number[], number[]] = [[], []];
    const moving = this.rust.heads(COUNT, true);
    for (let i = 0; i < moving.length; i += 3) {
      const d = new Vector3(moving[i], moving[i + 1], moving[i + 2]);
      (RADIUS * Math.acos(Math.min(1, d.dot(GATE))) < patch ? inPit : around).push(d.x, d.y, d.z);
    }
    this.bag = this.pair(new Float32Array(inPit), this.shapes.near);
    this.rim = this.pair(new Float32Array(around), this.shapes.mid);

    const back = new MeshLambertMaterial({ color: "#cf7f62", side: DoubleSide });
    makeFluid(back);
    this.sheet = new Mesh(toGeometry(this.rust.sheet(this.inset)), back);
    this.sheet.receiveShadow = true;
    this.sheet.frustumCulled = false;
    this.group.add(this.sheet);
    this.setInside(false);
  }

  private pair(dirs: Float32Array, geo: BufferGeometry): Moving {
    const m = { dirs, outer: this.lay(dirs, 1), inner: this.lay(dirs, -1) };
    m.outer.geometry = m.inner.geometry = geo;
    return m;
  }

  /** ปูไขมันหนึ่งชั้น `side` 1 คือชั้นนอก -1 คือชั้นใน */
  private lay(dirs: Float32Array, side: 1 | -1): InstancedMesh {
    const mesh = new InstancedMesh(this.shapes.far, side === 1 ? this.skin : this.lining, dirs.length / 3);
    this.arrange(mesh, dirs, side, HEAD);
    tint(mesh, dirs, side === 1 ? OUTER_TINT : INNER_TINT);
    mesh.receiveShadow = side === 1;
    mesh.frustumCulled = false;
    this.group.add(mesh);
    return mesh;
  }

  private arrange(mesh: InstancedMesh, dirs: Float32Array, side: 1 | -1, size: number): void {
    const at = this.rust.place(dirs);
    if (side === -1) {
      for (let i = 0; i < at.length; i += 6) {
        for (let k = 0; k < 3; k++) {
          at[i + k]! -= at[i + 3 + k]! * this.thickness;
          at[i + 3 + k]! *= -1;
        }
      }
    }
    // หมุนรอบแกนตัวเองคนละมุม ขาจึงไม่ชี้ทางเดียวกันหมด
    const skip = this.blocked.get(dirs);
    for (let i = 0; i < mesh.count; i++) stand(mesh, i, at, i * 6, skip?.[i] ? 1e-4 : size, i * 2.4);
    mesh.instanceMatrix.needsUpdate = true;
  }

  /** เว้นไขมันตรงที่โปรตีนยืน รูของช่องจึงโล่งทะลุทั้งสองชั้น */
  clear(holes: readonly Hole[]): void {
    for (const t of [...this.tiles, this.rim]) {
      const at = this.rust.place(t.dirs);
      const skip = new Uint8Array(t.dirs.length / 3);
      const p = new Vector3();
      for (let i = 0; i < skip.length; i++) {
        p.fromArray(at, i * 6);
        if (holes.some((h) => h.at.distanceToSquared(p) < h.radius * h.radius)) skip[i] = 1;
      }
      if (!skip.includes(1)) continue;
      this.blocked.set(t.dirs, skip);
      this.arrangePair(t);
    }
  }

  private arrangePair(m: Moving, size = HEAD): void {
    this.arrange(m.outer, m.dirs, 1, size);
    this.arrange(m.inner, m.dirs, -1, size);
  }

  private rebuildSheet(): void {
    this.sheet.geometry.dispose();
    this.sheet.geometry = toGeometry(this.rust.sheet(this.inset));
  }

  private setInset(inset: number): void {
    if (inset === this.inset) return;
    this.inset = inset;
    this.rebuildSheet();
  }

  /** ปรับหลุม `bag` เลือกว่าให้ชิ้นที่เป็นถุงขยับด้วยไหม */
  setPit(close: number, sink: number, bag = true): void {
    this.rust.setPit(close, sink);
    if (bag) this.arrangePair(this.bag);
    this.arrangePair(this.rim);
    this.rebuildSheet();
  }

  /** ถุงละลายหายไป 1 คือเต็มขนาด 0 คือหมด */
  shrinkBag(k: number): void {
    this.arrangePair(this.bag, HEAD * Math.max(k, 1e-4));
  }

  showBag(on: boolean): void {
    this.bag.outer.visible = this.bag.inner.visible = on;
  }

  setInside(inside: boolean): void {
    this.inside = inside;
    this.inset = inside ? MIDDLE : BEHIND;
    this.sheet.material.color.set(inside ? "#e2a07e" : "#cf7f62");
    this.rebuildSheet();
    this.rim.outer.visible = !inside;
    this.rim.inner.visible = true;
    this.showBag(!inside);
  }

  private cullGate(eye: Vector3): void {
    const gap = GATE.clone().multiplyScalar(RADIUS).distanceTo(eye);
    for (const m of [this.bag, this.rim]) {
      const close = this.busy || gap < 9;
      m.outer.geometry =
        this.busy || (m === this.bag && gap < 9) ? this.shapes.near : gap < 14 ? this.shapes.mid : this.shapes.far;
      m.inner.geometry = this.inside && !this.busy ? this.shapes.far : this.shapes.mid;
      if (m === this.rim) m.inner.visible = this.inside || close;
      else if (!this.inside) m.inner.visible = close;
    }
    if (!this.inside) return;
    // ข้างในเห็นแค่ไขมันชั้นใน แผ่นตรงประตูปิดสนิทแล้วจึงวาดเหมือนแผ่นอื่น
    if (!this.busy) this.bag.inner.visible = true;
  }

  /** เลือกว่าแผ่นไหนต้องวาด ละเอียดแค่ไหน */
  cull(eye: Vector3): void {
    const d = eye.length();
    const horizon = RADIUS / Math.max(d, RADIUS + 0.4);
    this.cullGate(eye);
    if (!this.inside && !this.busy) this.setInset(d > FAR_AWAY ? SHALLOW : BEHIND);
    for (const t of this.tiles) {
      const gap = t.center.distanceTo(eye) - t.reach;
      if (this.inside) {
        t.outer.visible = false;
        t.inner.visible = true;
        t.inner.geometry = gap < 3 ? this.shapes.mid : this.shapes.far;
        continue;
      }
      const seen = t.center.dot(eye) / (d * t.center.length()) > horizon - 0.34;
      t.outer.visible = seen;
      // ชั้นในกับขาเห็นได้เฉพาะตอนอยู่ใกล้พอจะมองลอดระหว่างหัว
      t.inner.visible = seen && gap < 3.6;
      t.outer.geometry = gap < 1.8 ? this.shapes.near : gap < 7 ? this.shapes.mid : this.shapes.far;
      t.inner.geometry = this.shapes.mid;
    }
  }
}
