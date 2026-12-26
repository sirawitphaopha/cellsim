import { Group, InstancedMesh, Matrix4, type Mesh, Quaternion, Vector3 } from "three";
import type { Assets } from "./assets.ts";

interface Mote {
  t: number;
  life: number;
  from: Vector3;
  to: Vector3;
  bend: Vector3;
}

const PROTONS = 90;

/** ของที่วิ่งเข้าออกไมโทคอนเดรีย โปรตอนผ่านกังหัน อาหารกับออกซิเจนเข้า ATP ออก */
export class MitoFlow {
  readonly group = new Group();
  private readonly protons: InstancedMesh;
  private readonly phase: number[] = [];
  private readonly pools: Record<"oxygen" | "fuel" | "atp", { mesh: InstancedMesh; motes: Mote[]; scale: number }>;
  private serial = 0;

  constructor(
    assets: Assets,
    private readonly sites: readonly number[],
  ) {
    const make = (model: string, n: number): InstancedMesh => {
      const src = assets.surface.get(model) as Mesh;
      const mesh = new InstancedMesh(src.geometry, src.material, n);
      mesh.frustumCulled = false;
      mesh.count = 0;
      this.group.add(mesh);
      return mesh;
    };
    this.protons = make("Proton", PROTONS);
    for (let i = 0; i < PROTONS; i++) this.phase.push((i * 0.618) % 1);
    this.pools = {
      oxygen: { mesh: make("Oxygen", 40), motes: [], scale: 1.1 },
      fuel: { mesh: make("Pyruvate", 30), motes: [], scale: 0.9 },
      atp: { mesh: make("Atp", 60), motes: [], scale: 0.95 },
    };
  }

  private site(i: number, along: number): Vector3 {
    const s = this.sites;
    const k = (i % (s.length / 6)) * 6;
    return new Vector3(s[k]! + s[k + 3]! * along, s[k + 1]! + s[k + 4]! * along, s[k + 2]! + s[k + 5]! * along);
  }

  /** อาหารหรือออกซิเจนลอยลงมาทางช่องหลังคา */
  feed(what: "oxygen" | "fuel"): void {
    const pool = this.pools[what];
    for (let i = 0; i < 7; i++) {
      const n = this.serial++;
      const x = Math.sin(n * 2.4) * 2.1;
      const from = new Vector3(x * 1.3 + (what === "oxygen" ? 1 : -1), 4.2 + (n % 3) * 0.4, 1.6 + Math.cos(n * 1.7));
      const to = new Vector3(x, 0.1 + 0.4 * Math.sin(n), Math.cos(n * 3.1) * 0.8);
      pool.motes.push({ t: -i * 0.12, life: 1.7, from, to, bend: new Vector3(0, 0.6, 0.4) });
    }
  }

  update(dt: number, gradient: number, made: number): void {
    for (let i = 0; i < made; i++) {
      const n = this.serial++ * 37;
      const from = this.site(n, 0.3);
      const to = new Vector3(from.x * 1.5, 4.4, 1.2 + from.z + Math.sin(n) * 1.2);
      this.pools.atp.motes.push({ t: 0, life: 2.6, from, to, bend: new Vector3(0, 0.3, 0.5) });
    }
    const [m, p, q, s] = [new Matrix4(), new Vector3(), new Quaternion(), new Vector3()];
    this.protons.count = gradient > 0.01 ? PROTONS : 0;
    for (let i = 0; i < this.protons.count; i++) {
      this.phase[i] = (this.phase[i]! + dt * (0.25 + gradient * 0.8)) % 1;
      const t = this.phase[i]!;
      // เริ่มจากช่องในคริสตี ลอดฐานกังหัน แล้วออกไปในเมทริกซ์
      p.copy(this.site(i * 5 + 1, -0.12 + t * 0.62));
      p.x += Math.sin(t * 9 + i) * 0.05 * t;
      m.compose(p, q, s.setScalar(1.1 * Math.sin(Math.PI * t) * Math.min(1, gradient * 3)));
      this.protons.setMatrixAt(i, m);
    }
    this.protons.instanceMatrix.needsUpdate = true;

    for (const pool of Object.values(this.pools)) {
      pool.motes = pool.motes.filter((o) => (o.t += dt) < o.life).slice(-pool.mesh.instanceMatrix.count);
      pool.mesh.count = pool.motes.length;
      pool.motes.forEach((o, i) => {
        const t = Math.max(0, o.t / o.life);
        const k = t * t * (3 - 2 * t);
        p.lerpVectors(o.from, o.to, k).addScaledVector(o.bend, Math.sin(Math.PI * t));
        const show = o.t < 0 ? 0 : Math.min(1, t * 8, (1 - t) * 5);
        q.set(Math.sin(t * 3 + i), Math.cos(t * 2 + i), 0.4, 1).normalize();
        pool.mesh.setMatrixAt(i, m.compose(p, q, s.setScalar(Math.max(1e-4, pool.scale * show))));
      });
      pool.mesh.instanceMatrix.needsUpdate = true;
    }
  }
}
