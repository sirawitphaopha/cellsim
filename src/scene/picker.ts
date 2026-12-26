import { type PerspectiveCamera, Raycaster, Vector2, Vector3 } from "three";
import type { PartId } from "../game/catalog.ts";
import { drift } from "./fluid.ts";
import type { Column } from "./interior.ts";
import { RADIUS } from "./membrane.ts";
import type { MitoView } from "./mito.ts";
import type { Target } from "./receptors.ts";

export interface Hit {
  id: PartId;
  /** ตัวที่เลือก ใช้วางวงแหวนให้ลอยตามไป ไม่มีคือไม่ต้องวาง */
  target: Target | null;
  /** จุดที่กดบนผิว */
  point: Vector3 | null;
}

/** หาของใต้เมาส์ด้วยทรงกลมกับเส้นแทนผิวจริง เร็วพอที่จะทำทุกครั้งที่ขยับเมาส์ */
export class Picker {
  private readonly ray = new Raycaster();

  aim(x: number, y: number, camera: PerspectiveCamera): void {
    this.ray.setFromCamera(new Vector2(x, y), camera);
  }

  private sphere(center: Vector3, r: number): number {
    const { origin, direction } = this.ray.ray;
    const v = center.clone().sub(origin);
    const along = v.dot(direction);
    if (along < 0) return Infinity;
    const miss = v.lengthSq() - along * along;
    return miss > r * r ? Infinity : along - Math.sqrt(r * r - miss);
  }

  private capsule(c: Column, r: number): number {
    const p = new Vector3();
    const q = new Vector3();
    const far = this.ray.ray.at(40, new Vector3());
    const d2 = this.closest(this.ray.ray.origin, far, c.a, c.b, p, q);
    return d2 > r * r ? Infinity : p.distanceTo(this.ray.ray.origin) - r;
  }

  /** ระยะกำลังสองที่ใกล้ที่สุดของเส้นสองเส้น พร้อมจุดบนแต่ละเส้น */
  private closest(a: Vector3, b: Vector3, c: Vector3, d: Vector3, onAb: Vector3, onCd: Vector3): number {
    const u = b.clone().sub(a);
    const v = d.clone().sub(c);
    const w = a.clone().sub(c);
    const [uu, uv, vv, uw, vw] = [u.dot(u), u.dot(v), v.dot(v), u.dot(w), v.dot(w)];
    const den = uu * vv - uv * uv;
    const clamp = (x: number): number => Math.min(1, Math.max(0, x));
    let s = den > 1e-6 ? clamp((uv * vw - vv * uw) / den) : 0;
    const t = clamp((uv * s + vw) / Math.max(vv, 1e-6));
    s = clamp((uv * t - uw) / Math.max(uu, 1e-6));
    onAb.copy(a).addScaledVector(u, s);
    onCd.copy(c).addScaledVector(v, t);
    return onAb.distanceToSquared(onCd);
  }

  outside(targets: readonly Target[]): Hit | null {
    const wall = this.sphere(new Vector3(), RADIUS - 0.2);
    let best: Target | null = null;
    let near = wall + 0.6;
    const at = new Vector3();
    for (const t of targets) {
      drift(t.root, at).addScaledVector(t.out, t.mid);
      const d = this.sphere(at, t.reach);
      if (d < near) [near, best] = [d, t];
    }
    if (best) return { id: best.id, target: best, point: null };
    return Number.isFinite(wall) ? { id: "membrane", target: null, point: this.ray.ray.at(wall, new Vector3()) } : null;
  }

  /** จุดบนเส้นสายตาที่อยู่บนระนาบซึ่งหันหากล้องและผ่าน `through` ใช้ลากของตามเมาส์ */
  onPlane(through: Vector3, camera: PerspectiveCamera): Vector3 {
    const facing = camera.getWorldDirection(new Vector3());
    const { origin, direction } = this.ray.ray;
    const t = through.clone().sub(origin).dot(facing) / Math.max(0.05, direction.dot(facing));
    return origin.clone().addScaledVector(direction, t);
  }

  /** จุดเหนือผิวเซลล์ใต้เมาส์ ไม่โดนเซลล์ได้ null */
  overCell(): Vector3 | null {
    const d = this.sphere(new Vector3(), RADIUS + 0.85);
    return Number.isFinite(d) ? this.ray.ray.at(d, new Vector3()) : null;
  }

  /** ตัวแรกที่เส้นสายตาโดน ใช้กับโมเลกุลที่ลอยอยู่ ไม่นับตัวที่เซลล์บัง */
  first(count: number, at: (i: number, out: Vector3) => number): number {
    let near = this.sphere(new Vector3(), RADIUS - 0.4);
    let best = -1;
    const p = new Vector3();
    for (let i = 0; i < count; i++) {
      const reach = at(i, p);
      if (reach <= 0) continue;
      const d = this.sphere(p, reach);
      if (d < near) [near, best] = [d, i];
    }
    return best;
  }

  inside(mito: MitoView, columns: readonly Column[]): Hit | null {
    let hit: Hit | null = null;
    let near = this.capsule(mito.core, mito.radius);
    if (Number.isFinite(near)) hit = { id: "mito", target: null, point: null };
    for (const c of columns) {
      const d = this.capsule(c, 0.26);
      if (d < near) [near, hit] = [d, { id: "skeleton", target: null, point: null }];
    }
    if (hit?.id === "mito" && mito.isOpen && mito.machines.some((m) => Number.isFinite(this.sphere(m, 0.17)))) {
      hit = { id: "synthase", target: null, point: null };
    }
    return hit;
  }
}
