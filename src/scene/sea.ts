import { Euler, Group, InstancedMesh, Matrix4, type Mesh, Quaternion, Vector3 } from "three";
import { Water } from "../wasm/pkg/cell_wasm.js";
import type { Assets } from "./assets.ts";

/** เลขชนิดตรงกับลำดับที่ส่งให้ฝั่ง Rust */
export const KIND = { ldl: 0, glucose: 1, sodium: 2 } as const;

/** `grip` คือรัศมีที่หยิบได้ กว้างกว่าตัวจริงเล็กน้อยให้จับง่าย */
const STOCK: readonly { model: string; name: string; count: number; scale: number; grip: number }[] = [
  { model: "Ldl", name: "อนุภาค LDL", count: 15, scale: 1, grip: 0.5 },
  { model: "Glucose", name: "กลูโคส", count: 100, scale: 0.98, grip: 0.36 },
  { model: "Sodium", name: "โซเดียมไอออน", count: 160, scale: 1.35, grip: 0.24 },
  { model: "Potassium", name: "โพแทสเซียมไอออน", count: 20, scale: 1.3, grip: 0.24 },
  { model: "Chloride", name: "คลอไรด์ไอออน", count: 110, scale: 1.3, grip: 0.24 },
  { model: "Oxygen", name: "ออกซิเจน", count: 70, scale: 1.3, grip: 0.26 },
  { model: "Albumin", name: "อัลบูมิน", count: 110, scale: 1.5, grip: 0.36 },
];

/** สารน้ำรอบเซลล์ โมเลกุลลอยตามกระแส หยิบลากไปใส่ช่องของมันได้ */
export class Sea {
  readonly group = new Group();
  private readonly water: Water;
  private at: Float32Array = new Float32Array();
  private readonly meshes: InstancedMesh[] = [];
  private readonly pose: { spin: Quaternion; axis: Vector3 }[] = [];
  /** ลำดับเริ่มของแต่ละชนิดในรายการรวม */
  private readonly kindOf: number[] = [];

  constructor(assets: Assets, ports: Float32Array) {
    this.water = new Water(new Uint32Array(STOCK.map((s) => s.count)), ports, 12);
    STOCK.forEach((s, kind) => {
      const src = assets.surface.get(s.model) as Mesh;
      const mesh = new InstancedMesh(src.geometry, src.material, s.count);
      mesh.frustumCulled = false;
      this.meshes.push(mesh);
      this.group.add(mesh);
      for (let i = 0; i < s.count; i++) {
        this.kindOf.push(kind);
        const spin = new Quaternion().setFromEuler(new Euler(i * 1.7, i * 2.3, i * 0.9));
        this.pose.push({ spin, axis: new Vector3(Math.sin(i), Math.cos(i * 1.3), Math.sin(i * 0.7)).normalize() });
      }
    });
  }

  get total(): number {
    return this.at.length / 4;
  }

  nameOf(i: number): string {
    return STOCK[this.kindOf[i] ?? 0]!.name;
  }

  /** ตำแหน่งของตัวที่ i คืนรัศมีที่หยิบได้ ตัวที่กำลังลอดช่องหยิบไม่ได้ */
  spot(i: number, out: Vector3): number {
    out.fromArray(this.at, i * 4);
    return this.at[i * 4 + 3]! > 0.9 ? STOCK[this.kindOf[i] ?? 0]!.grip : 0;
  }

  hold(i: number, p: Vector3): void {
    this.water.hold(i, p.x, p.y, p.z);
  }

  release(): void {
    this.water.release();
  }

  /** เลขชนิดที่มือพาลอดช่องสำเร็จเมื่อครู่ */
  delivered(): number | undefined {
    return this.water.takeDelivered();
  }

  update(dt: number, ports: Float32Array, eye: Vector3): void {
    this.water.movePorts(ports);
    this.water.step(dt);
    const d = (this.at = this.water.drifters());
    const [m, p, q, s] = [new Matrix4(), new Vector3(), new Quaternion(), new Vector3()];
    let n = 0;
    this.meshes.forEach((mesh, k) => {
      const scale = STOCK[k]!.scale;
      for (let i = 0; i < mesh.count; i++, n++) {
        const o = this.pose[n]!;
        o.spin.premultiply(q.setFromAxisAngle(o.axis, dt * 0.5)).normalize();
        p.fromArray(d, n * 4);
        // ของที่ลอยมาจ่อหน้ากล้องหดหายไป ไม่บังจอ
        const room = Math.min(1, Math.max(0, (p.distanceTo(eye) - 1.3) * 0.8));
        mesh.setMatrixAt(i, m.compose(p, o.spin, s.setScalar(Math.max(1e-4, scale * d[n * 4 + 3]! * room))));
      }
      mesh.instanceMatrix.needsUpdate = true;
    });
  }
}
