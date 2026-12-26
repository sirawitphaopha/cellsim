import { Group, InstancedMesh, Matrix4, type Mesh, Quaternion, Vector3 } from "three";
import { Cytosol, actin, microtubules, ropes } from "../wasm/pkg/cell_wasm.js";
import { type Assets, span, stand } from "./assets.ts";

/** ความยาวของไมโครทิวบูลหนึ่งท่อนที่ปั้นไว้ */
const SEGMENT = 0.64;

export interface Column {
  a: Vector3;
  b: Vector3;
}

const CROWD = [
  { model: "Atp", count: 26, scale: 0.85 },
  { model: "Glucose", count: 30, scale: 0.85 },
  { model: "Potassium", count: 70, scale: 0.8 },
  { model: "Oxygen", count: 30, scale: 0.8 },
  { model: "Pyruvate", count: 26, scale: 0.8 },
] as const;

/** ข้างในเซลล์ โครงร่างกับของที่ลอยในไซโทซอล */
export class Interior {
  readonly group = new Group();
  readonly columns: Column[] = [];
  private readonly cytosol: Cytosol;
  private readonly crowd: { mesh: InstancedMesh; scale: number; from: number }[] = [];
  private readonly spin: Quaternion[] = [];

  constructor(
    private readonly assets: Assets,
    core: Column,
    radius: number,
  ) {
    const [a, b] = [new Float32Array(core.a.toArray()), new Float32Array(core.b.toArray())];
    const hub = new Float32Array([1.2, -6.9, -3.4]);
    this.addColumns(microtubules(20, hub, a, b, radius + 0.35));
    this.addBeams("Actin", actin(270), 1);
    this.addBeams("Filament", ropes(16, a, b, radius + 0.3), 0.9);
    let n = 0;
    for (const s of CROWD) {
      this.crowd.push({ mesh: this.stock(s.model, s.count), scale: s.scale, from: n });
      n += s.count;
    }
    this.cytosol = new Cytosol(n, a, b, radius + 0.15);
    for (let i = 0; i < n; i++)
      this.spin.push(new Quaternion(Math.sin(i), Math.cos(i * 2), Math.sin(i * 3), 1).normalize());
  }

  private stock(name: string, n: number): InstancedMesh {
    const src = this.assets.surface.get(name) as Mesh;
    const mesh = new InstancedMesh(src.geometry, src.material, n);
    mesh.frustumCulled = false;
    this.group.add(mesh);
    return mesh;
  }

  /** ต่อท่อนไมโครทิวบูลจากศูนย์รวมไปจนเกือบถึงเยื่อหุ้ม มีปลอกรัดเป็นช่วง */
  private addColumns(ends: Float32Array): void {
    const pieces: number[] = [];
    const joints: number[] = [];
    for (let i = 0; i < ends.length; i += 6) {
      const p = new Vector3().fromArray(ends, i);
      const q = new Vector3().fromArray(ends, i + 3);
      this.columns.push({ a: p, b: q });
      const d = q.clone().sub(p);
      const count = Math.floor(d.length() / SEGMENT);
      d.normalize();
      for (let k = 0; k < count; k++) {
        const at = p.clone().addScaledVector(d, k * SEGMENT);
        pieces.push(...at.toArray(), ...d.toArray());
        if (k % 4 === 2) joints.push(...at.toArray(), ...d.toArray());
      }
    }
    const shafts = this.stock("Microtubule", pieces.length / 6);
    const collars = this.stock("Collar", joints.length / 6);
    for (let i = 0; i < shafts.count; i++) stand(shafts, i, pieces, i * 6, 1);
    for (let i = 0; i < collars.count; i++) stand(collars, i, joints, i * 6, 1);
  }

  /** ท่อนที่ยืดให้พาดระหว่างสองจุดพอดี */
  private addBeams(name: string, ends: Float32Array, thick: number): void {
    const mesh = this.stock(name, ends.length / 6);
    for (let i = 0; i < mesh.count; i++) span(mesh, i, ends, i * 6, thick);
  }

  update(dt: number, eye: Vector3): void {
    this.cytosol.step(dt);
    const at = this.cytosol.motes();
    const [m, p, s] = [new Matrix4(), new Vector3(), new Vector3()];
    for (const c of this.crowd) {
      for (let i = 0; i < c.mesh.count; i++) {
        p.fromArray(at, (c.from + i) * 3);
        // ของที่ลอยมาจ่อหน้ากล้องหดหายไป ไม่บังจอ
        const room = Math.min(1, Math.max(1e-3, p.distanceTo(eye) - 1.2));
        c.mesh.setMatrixAt(i, m.compose(p, this.spin[c.from + i]!, s.setScalar(c.scale * room)));
      }
      c.mesh.instanceMatrix.needsUpdate = true;
    }
  }
}
