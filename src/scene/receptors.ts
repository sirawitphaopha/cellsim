import { Group, InstancedMesh, type Mesh, type MeshStandardMaterial, Vector3 } from "three";
import type { PartId } from "../game/catalog.ts";
import { type Assets, stand } from "./assets.ts";
import { drift, fluidShadow, makeFluid } from "./fluid.ts";
import { GATE, type MembraneView, RADIUS } from "./membrane.ts";

interface Kind {
  id: PartId;
  model: string;
  count: number;
  scale: number;
  /** จุดกลางที่ใช้กด อยู่เหนือผิวเท่าไหร่ และรัศมี */
  mid: number;
  reach: number;
  /** รัศมีที่โปรตีนกินที่ในเยื่อหุ้ม */
  girth: number;
}

const KINDS: readonly Kind[] = [
  { id: "ldlr", model: "LdlReceptor", count: 14, scale: 0.72, mid: 0.6, reach: 0.55, girth: 0.14 },
  { id: "gpcr", model: "Gpcr", count: 32, scale: 1.05, mid: 0.25, reach: 0.42, girth: 0.42 },
  { id: "channel", model: "IonChannel", count: 28, scale: 1.05, mid: 0.2, reach: 0.5, girth: 0.72 },
  { id: "glut", model: "Glut", count: 28, scale: 1.05, mid: 0.2, reach: 0.45, girth: 0.66 },
  { id: "glyco", model: "Glycoprotein", count: 74, scale: 1, mid: 0.6, reach: 0.5, girth: 0.14 },
];

/** ปากช่องอยู่เหนือผิวเท่านี้ */
const MOUTH = 0.55;

export interface Target {
  id: PartId;
  /** ฐานบนผิวเยื่อหุ้มก่อนไหล */
  root: Vector3;
  out: Vector3;
  /** จุดกลางที่ใช้กดอยู่เหนือฐานเท่าไหร่ */
  mid: number;
  reach: number;
}

/** ตัวสุ่มที่ได้ผลเดิมทุกครั้ง ตัวรับจึงอยู่ที่เดิมทุกครั้งที่เปิด */
function random(seed: number): () => number {
  let s = seed;
  return () => {
    s = (s * 16807) % 2147483647;
    return s / 2147483647;
  };
}

export class Receptors {
  readonly group = new Group();
  private readonly sets: { kind: Kind; mesh: InstancedMesh; dirs: Float32Array; yaw: number[]; at: Float32Array }[] =
    [];
  private readonly gate: InstancedMesh;
  private readonly gateDirs: Float32Array;
  private readonly eye = new Vector3();
  private mouths: { root: Vector3; up: Vector3 }[] = [];
  targets: Target[] = [];

  constructor(
    assets: Assets,
    private readonly membrane: MembraneView,
  ) {
    const rnd = random(77);
    const taken: Vector3[] = [];
    const free = (): Vector3 => {
      for (let n = 0; ; n++) {
        const y = rnd() * 2 - 1;
        const a = rnd() * Math.PI * 2;
        const r = Math.sqrt(1 - y * y);
        const d = new Vector3(r * Math.cos(a), y, r * Math.sin(a));
        // ลองนานแล้วยังไม่ว่าง ยอมให้ชิดกันได้ ดีกว่าวนไม่จบ
        const gap = n < 400 ? 1.45 : 0.9;
        if (RADIUS * d.angleTo(GATE) > 4.1 && taken.every((t) => RADIUS * t.angleTo(d) > gap)) {
          taken.push(d);
          return d;
        }
        if (n > 800) return d;
      }
    };
    const shadow = fluidShadow();
    const make = (kind: Kind, n: number): InstancedMesh => {
      const src = assets.surface.get(kind.model) as Mesh;
      const skin = (src.material as MeshStandardMaterial).clone();
      makeFluid(skin);
      const mesh = new InstancedMesh(src.geometry, skin, n);
      mesh.customDepthMaterial = shadow;
      mesh.castShadow = mesh.receiveShadow = true;
      mesh.frustumCulled = false;
      this.group.add(mesh);
      return mesh;
    };
    for (const kind of KINDS) {
      const dirs = new Float32Array(kind.count * 3);
      const yaw: number[] = [];
      for (let i = 0; i < kind.count; i++) {
        free().toArray(dirs, i * 3);
        yaw.push(rnd() * Math.PI * 2);
      }
      this.sets.push({ kind, mesh: make(kind, kind.count), dirs, yaw, at: membrane.rust.place(dirs) });
    }
    // กลุ่มตัวรับ LDL ที่ประตู ยืนล้อมเป็นวง หันแขนเข้ากลาง
    const u = new Vector3(0, 1, 0).addScaledVector(GATE, -GATE.y).normalize();
    const v = new Vector3().crossVectors(GATE, u);
    this.gateDirs = new Float32Array(18);
    for (let i = 0; i < 6; i++) {
      const a = (i / 6) * Math.PI * 2;
      const d = GATE.clone()
        .addScaledVector(u, Math.cos(a) * 0.098)
        .addScaledVector(v, Math.sin(a) * 0.098);
      d.normalize().toArray(this.gateDirs, i * 3);
    }
    membrane.clear(
      this.sets.flatMap((s) =>
        Array.from({ length: s.kind.count }, (_, i) => ({
          at: new Vector3().fromArray(s.at, i * 6),
          radius: s.kind.girth,
        })),
      ),
    );
    this.gate = make(KINDS[0]!, 6);
    this.followPit();
  }

  /** ตัวรับที่ประตูจมลงไปพร้อมเยื่อหุ้ม */
  followPit(): void {
    const at = this.membrane.rust.place(this.gateDirs);
    const inward = new Vector3();
    const x = new Vector3();
    const centre = GATE.clone().multiplyScalar(RADIUS);
    for (let i = 0; i < 6; i++) {
      const o = new Vector3().fromArray(at, i * 6 + 3);
      inward
        .fromArray(at, i * 6)
        .sub(centre)
        .negate()
        .addScaledVector(o, -inward.dot(o))
        .normalize();
      // หามุมหมุนรอบแกนของตัวเองที่ทำให้แขน (แกน x ของโมเดล) ชี้เข้ากลาง
      stand(this.gate, i, at, i * 6, 0.5);
      const m = this.gate.instanceMatrix.array;
      x.set(m[i * 16]!, m[i * 16 + 1]!, m[i * 16 + 2]!).normalize();
      const z = new Vector3(m[i * 16 + 8], m[i * 16 + 9], m[i * 16 + 10]).normalize();
      stand(this.gate, i, at, i * 6, 0.5, -Math.atan2(inward.dot(z), inward.dot(x)));
    }
    this.gate.instanceMatrix.needsUpdate = true;
  }

  /** วางเฉพาะตัวที่ฝั่งกล้องเห็น คืนค่าว่ามีการเปลี่ยนชุดไหม */
  cull(eye: Vector3): boolean {
    if (this.targets.length && this.eye.angleTo(eye) < 0.06 && Math.abs(this.eye.length() - eye.length()) < 1)
      return false;
    this.eye.copy(eye);
    const d = eye.length();
    const horizon = Math.min(0.92, RADIUS / d) - 0.3;
    this.targets = [];
    for (const s of this.sets) {
      let n = 0;
      for (let i = 0; i < s.kind.count; i++) {
        const out = new Vector3().fromArray(s.at, i * 6 + 3);
        if (out.dot(eye) / d < horizon) continue;
        stand(s.mesh, n++, s.at, i * 6, s.kind.scale, s.yaw[i]);
        const root = new Vector3().fromArray(s.at, i * 6);
        this.targets.push({ id: s.kind.id, root, out, mid: s.kind.mid, reach: s.kind.reach });
      }
      s.mesh.count = n;
      s.mesh.instanceMatrix.needsUpdate = true;
    }
    const root = new Vector3().fromArray(this.membrane.rust.place(new Float32Array(GATE.toArray())));
    this.targets.push({ id: "ldlr", root, out: GATE.clone(), mid: 0.4, reach: 1.25 });
    return true;
  }

  /** ข้างในเซลล์ วาดเฉพาะโปรตีนที่อยู่ในทางที่มอง เห็นปลายที่ทะลุเข้ามาในผนัง */
  cullInside(eye: Vector3, facing: Vector3): void {
    this.targets = [];
    const to = new Vector3();
    for (const s of this.sets) {
      let n = 0;
      for (let i = 0; i < s.kind.count; i++) {
        if (
          to
            .fromArray(s.at, i * 6)
            .sub(eye)
            .normalize()
            .dot(facing) < 0.6
        )
          continue;
        stand(s.mesh, n++, s.at, i * 6, s.kind.scale, s.yaw[i]);
      }
      s.mesh.count = n;
      s.mesh.instanceMatrix.needsUpdate = true;
    }
  }

  /** ปากช่องของโมเลกุลแต่ละชนิด ส่งให้ฝั่ง Rust ตัวเลขชุดละเจ็ด */
  ports(kinds: Partial<Record<PartId, number>>): Float32Array {
    const out: number[] = [];
    this.mouths = [];
    for (const s of this.sets) {
      const k = kinds[s.kind.id];
      if (k === undefined) continue;
      for (let i = 0; i < s.kind.count; i++) {
        const root = new Vector3().fromArray(s.at, i * 6);
        const up = new Vector3().fromArray(s.at, i * 6 + 3);
        this.mouths.push({ root, up });
        out.push(...root.clone().addScaledVector(up, MOUTH).toArray(), ...up.toArray(), k);
      }
    }
    return new Float32Array(out);
  }

  /** ปากช่องตอนนี้หลังไหลไปกับเยื่อหุ้ม ลำดับเดียวกับ `ports` */
  portsNow(): Float32Array {
    const out = new Float32Array(this.mouths.length * 3);
    const p = new Vector3();
    this.mouths.forEach((m, i) =>
      drift(m.root, p)
        .addScaledVector(m.up, MOUTH)
        .toArray(out, i * 3),
    );
    return out;
  }
}
