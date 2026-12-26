import { Group, Mesh, MeshStandardMaterial, Quaternion, Vector3 } from "three";
import { discover, setState } from "../game/store.ts";
import type { Assets } from "./assets.ts";
import type { CameraRig, Pose } from "./camera.ts";
import { flowing } from "./fluid.ts";
import { GATE, type MembraneView, RADIUS } from "./membrane.ts";
import type { Receptors } from "./receptors.ts";

const ease = (t: number): number => {
  const k = Math.min(1, Math.max(0, t));
  return k * k * (3 - 2 * k);
};

/** ช่วงเวลาเป็นวินาทีนับจากเลือกโมเลกุลถูก */
const LAND = 1.8;
const CLOSED = 9.4;
const SUNK = 11.4;
const OPENED = 14;
const END = 15.8;
const SINK = 2.3;

const CAPTIONS: readonly [number, string][] = [
  [0, "LDL จับกับตัวรับได้พอดี"],
  [LAND, "เยื่อหุ้มเว้าลงเป็นหลุม พา LDL กับตัวรับลงไปด้วยกัน"],
  [CLOSED - 0.8, "ปากหลุมปิดเข้าหากัน กลายเป็นถุงที่หลุดเข้ามาในเซลล์"],
  [SUNK, "โครงคลาทรินที่หุ้มถุงอยู่กำลังแยกตัวออก"],
  [OPENED, "ถึงข้างในเซลล์แล้ว"],
];

const UP = new Vector3(0, 1, 0).addScaledVector(GATE, -GATE.y).normalize();
const SIDE = new Vector3().crossVectors(UP, GATE);

/** ท่ากล้องหน้าประตู */
export function gatePose(): Pose & { up: Vector3 } {
  // ยืนใกล้ผิวแล้วมองไปตามแนวผิว ตัวรับจึงตั้งตรงในจอ
  return {
    pos: GATE.clone()
      .multiplyScalar(RADIUS + 3.1)
      .addScaledVector(UP, -4.9)
      .addScaledVector(SIDE, 0.7),
    look: GATE.clone()
      .multiplyScalar(RADIUS + 0.35)
      .addScaledVector(UP, 0.2),
    up: GATE.clone(),
  };
}

/** การเดินทางเข้าเซลล์ผ่านตัวรับ (receptor-mediated endocytosis) */
export class Journey {
  readonly group = new Group();
  private readonly cargo: Mesh;
  private readonly cage: Mesh;
  private time = -1;
  private entered = false;

  constructor(
    assets: Assets,
    private readonly membrane: MembraneView,
    private readonly receptors: Receptors,
    private readonly rig: CameraRig,
    private readonly hooks: { enter: () => void; done: () => void },
  ) {
    const copy = (name: string): Mesh => {
      const src = assets.surface.get(name) as Mesh;
      return new Mesh(src.geometry, (src.material as MeshStandardMaterial).clone());
    };
    this.cargo = copy("Ldl");
    this.cage = copy("Clathrin");
    (this.cage.material as MeshStandardMaterial).transparent = true;
    this.group.add(this.cargo, this.cage);
    this.reset();
  }

  get running(): boolean {
    return this.time >= 0;
  }

  reset(): void {
    this.time = -1;
    this.entered = false;
    this.cargo.visible = this.cage.visible = false;
  }

  start(): void {
    this.reset();
    this.time = 0;
    this.membrane.busy = true;
    this.cargo.visible = true;
    this.cargo.scale.setScalar(1);
    this.rig.glide(0.01);
  }

  /** ข้ามไปตอนจบ */
  skip(): void {
    if (!this.running) return;
    if (!this.entered) this.enter();
    this.finish();
  }

  private enter(): void {
    this.entered = true;
    this.hooks.enter();
    // เยื่อหุ้มกลับมาเรียบ เหลือถุงที่หลุดเข้ามาค้างไว้ที่เดิม
    this.membrane.setPit(0, 0, false);
    this.membrane.showBag(true);
    discover("clathrin", false);
  }

  private finish(): void {
    this.reset();
    flowing.value = 1;
    this.membrane.busy = false;
    this.membrane.showBag(false);
    this.membrane.setPit(0, 0, true);
    this.receptors.followPit();
    this.hooks.done();
  }

  private center(close: number, sink: number): Vector3 {
    this.membrane.rust.setPit(close, sink);
    return new Vector3().fromArray(this.membrane.rust.vesicleCenter());
  }

  update(dt: number): void {
    if (this.time < 0) return;
    // เครื่องที่วาดช้าไม่กระโดดข้ามฉาก
    this.time += Math.min(dt, 0.06);
    const t = this.time;
    for (const [at, text] of CAPTIONS) if (t >= at) setState({ caption: text });

    // ผิวนิ่งลงตอนเว้าเป็นถุง ไม่งั้นถุงเสียทรง
    flowing.value = this.entered ? 0.12 : 1 - 0.88 * ease(t / LAND);
    const close = ease((t - LAND) / (CLOSED - LAND));
    const sink = SINK * ease((t - CLOSED + 0.3) / (SUNK - CLOSED));
    if (!this.entered) {
      if (t > LAND) {
        this.membrane.setPit(close, sink);
        this.receptors.followPit();
      }
      if (t >= SUNK) this.enter();
    }
    const mid = this.center(close, sink);
    if (this.entered) this.fade(t, mid);
    this.moveCargo(t, close, mid);
    this.moveCamera(t, mid);
    if (t >= END) this.finish();
  }

  private moveCargo(t: number, close: number, mid: Vector3): void {
    const floor = this.floor(close, mid);
    const start = GATE.clone()
      .multiplyScalar(RADIUS + 3.2)
      .addScaledVector(UP, 2.2)
      .addScaledVector(SIDE, -3.4);
    this.cargo.position.lerpVectors(start, floor, ease(t / LAND));
    this.cargo.quaternion.setFromAxisAngle(UP, t * 0.5);
  }

  /** จุดวาง LDL บนก้นหลุม ลอยเหนือแขนของตัวรับ */
  private floor(close: number, mid: Vector3): Vector3 {
    const bottom = this.membrane.rust.place(new Float32Array(GATE.toArray()));
    const p = new Vector3().fromArray(bottom).addScaledVector(GATE, 0.86);
    return close > 0.98 ? mid.clone().addScaledVector(GATE, -0.55) : p;
  }

  private moveCamera(t: number, mid: Vector3): void {
    const far = gatePose();
    const near = mid.clone().addScaledVector(GATE, 0.95).addScaledVector(UP, 0.35);
    const k = ease((t - LAND - 3) / (CLOSED - LAND - 3.6));
    const pos = far.pos.lerp(near, k);
    const look = far.look.lerp(this.cargo.position.clone().addScaledVector(UP, 0.1), Math.min(1, k * 1.6));
    // ตอนลงหลุมค่อย ๆ หมุนหัวกล้องกลับมาตั้งตรงกับโถงข้างใน
    const up = far.up.clone().lerp(UP, k).normalize();
    if (t < SUNK) {
      this.rig.pin({ pos, look, up });
      return;
    }
    // ถอยออกจากถุงแล้วหันไปมองโถงข้างใน
    const u = ease((t - SUNK - 0.9) / (END - SUNK - 1.2));
    pos.addScaledVector(GATE, -1.1 * u).addScaledVector(UP, 1.5 * u);
    look.lerp(new Vector3(0, -0.6, -0.8), ease((t - SUNK) / 2.2));
    this.rig.pin({ pos, look, up });
  }

  private fade(t: number, mid: Vector3): void {
    const u = (t - SUNK) / (OPENED - SUNK);
    this.membrane.rust.setPit(1, SINK);
    this.membrane.shrinkBag(1 - ease(u * 1.7));
    this.membrane.rust.setPit(0, 0);
    this.cage.visible = u < 1.15;
    this.cage.position.copy(mid);
    this.cage.scale.setScalar(1 + 0.9 * ease((u - 0.45) / 0.7));
    this.cage.quaternion.copy(new Quaternion().setFromAxisAngle(UP, t * 0.12));
    (this.cage.material as MeshStandardMaterial).opacity = 1 - ease((u - 0.5) / 0.6);
    this.cargo.scale.setScalar(Math.max(1e-3, 1 - ease((u - 0.55) / 0.5)));
  }
}
