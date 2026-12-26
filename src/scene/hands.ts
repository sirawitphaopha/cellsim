import { DoubleSide, Mesh, MeshBasicMaterial, RingGeometry, Vector3 } from "three";
import { partOf } from "../game/catalog.ts";
import { discover, getState, setState } from "../game/store.ts";
import type { CameraRig } from "./camera.ts";
import { drift, lifted } from "./fluid.ts";
import type { Interior } from "./interior.ts";
import type { MitoView } from "./mito.ts";
import { type Hit, Picker } from "./picker.ts";
import type { Receptors, Target } from "./receptors.ts";
import { KIND, type Sea } from "./sea.ts";

/** มือของผู้เล่น ชี้ กด และหยิบโมเลกุลลากไปใส่ช่อง */
export class Hands {
  /** วงแหวนใต้ตัวรับที่เลือก */
  readonly ring = new Mesh(
    new RingGeometry(0.86, 1, 48),
    new MeshBasicMaterial({ color: "#b9583c", side: DoubleSide, transparent: true, opacity: 0.9, depthWrite: false }),
  );
  private readonly picker = new Picker();
  private held = -1;
  private chosen: Target | null = null;
  private lift = 0;
  private noticeLeft = 0;

  constructor(
    private readonly canvas: HTMLCanvasElement,
    private readonly rig: CameraRig,
    private readonly receptors: Receptors,
    private readonly sea: Sea,
    private readonly mito: MitoView,
    private readonly interior: Interior,
  ) {
    this.ring.visible = false;
  }

  private pick(x: number, y: number): Hit | null {
    this.picker.aim(x, y, this.rig.camera);
    const { phase } = getState();
    if (phase === "outside") return this.picker.outside(this.receptors.targets);
    if (phase === "inside") return this.picker.inside(this.mito, this.interior.columns);
    return null;
  }

  molecule(x: number, y: number): number {
    if (getState().phase !== "outside") return -1;
    this.picker.aim(x, y, this.rig.camera);
    return this.picker.first(this.sea.total, (i, p) => this.sea.spot(i, p));
  }

  grab(x: number, y: number): boolean {
    this.held = this.molecule(x, y);
    if (this.held < 0) return false;
    setState({ hover: this.sea.nameOf(this.held) });
    this.canvas.style.cursor = "grabbing";
    this.carry(x, y);
    return true;
  }

  carry(x: number, y: number): void {
    if (this.held < 0) return;
    const p = new Vector3();
    this.sea.spot(this.held, p);
    this.picker.aim(x, y, this.rig.camera);
    // ลากผ่านเหนือเซลล์แล้วแนบลงไปที่ผิว ปล่อยตรงไหนจึงอยู่ตรงช่องที่ตาเห็น
    this.sea.hold(this.held, this.picker.overCell() ?? this.picker.onPlane(p, this.rig.camera));
  }

  drop(): void {
    this.held = -1;
    this.sea.release();
    this.canvas.style.cursor = "grab";
  }

  hover(x: number, y: number): void {
    const m = this.molecule(x, y);
    const id = m < 0 ? this.pick(x, y)?.id : undefined;
    setState({ hover: m >= 0 ? this.sea.nameOf(m) : id ? partOf(id).name : "" });
    this.canvas.style.cursor = id ? "pointer" : "grab";
  }

  /** วงแหวนใต้ตัวรับที่เลือก หรือฟอสโฟลิพิดที่ยกตัวขึ้นตรงจุดที่กด */
  mark(hit: Hit | null): void {
    this.chosen = hit?.target ?? null;
    this.ring.visible = this.chosen !== null;
    this.lift = hit?.point ? 1.5 : 0;
    if (hit?.point) Object.assign(lifted.value, { x: hit.point.x, y: hit.point.y, z: hit.point.z, w: 0 });
  }

  follow(dt: number): void {
    lifted.value.w += (this.lift - lifted.value.w) * (1 - Math.exp(-dt * 3.5));
    if (this.lift && getState().selected !== "membrane") this.lift = 0;
    if (!this.chosen) return;
    if (getState().selected !== this.chosen.id) return this.mark(null);
    drift(this.chosen.root, this.ring.position).addScaledVector(this.chosen.out, 0.3);
    this.ring.quaternion.setFromUnitVectors(new Vector3(0, 0, 1), this.chosen.out);
    this.ring.scale.setScalar(this.chosen.reach * 1.3);
  }

  tap(x: number, y: number): void {
    const hit = this.pick(x, y);
    this.mark(hit);
    if (hit) discover(hit.id);
    else setState({ selected: null });
  }

  tell(dt: number): void {
    const kind = this.sea.delivered();
    if (kind !== undefined) {
      const glucose = kind === KIND.glucose;
      setState({ notice: glucose ? "กลูโคสผ่านตัวขนส่ง GLUT เข้าเซลล์แล้ว" : "โซเดียมไหลผ่านช่องโซเดียมเข้าเซลล์แล้ว" });
      discover(glucose ? "glut" : "channel", false);
      this.noticeLeft = 6;
    }
    this.noticeLeft = Math.max(0, this.noticeLeft - dt);
    if (this.noticeLeft === 0) setState({ notice: "" });
  }
}
