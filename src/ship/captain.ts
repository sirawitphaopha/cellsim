import { Euler, type PerspectiveCamera, Quaternion, Vector3 } from "three";
import type { Orders } from "../dive/helm.ts";
import { Vessel } from "../wasm/pkg/cell_wasm.js";
import { type Control, CONTROLS, type Gauge, GAUGES, type Readings, REFUSALS, type Settings } from "./controls.ts";
import { nameOf, under } from "./point.ts";
import type { Part, ShipModel } from "./model.ts";
import type { ShipPlan } from "./plan.ts";
import { Sound } from "./sound.ts";

/** สิ่งที่ต้องแจ้งให้หน้าจอรู้ */
export interface Notes {
  hover: (text: string) => void;
  notice: (text: string) => void;
  place: (seat: number, suited: boolean) => void;
}

const flat = (n: number[][]): Float32Array => Float32Array.from(n.flat());
const clamp = (v: number, a = -1, b = 1): number => Math.max(a, Math.min(b, v));

const settingsOf = (vessel: Vessel): Settings => {
  const v = vessel.controls();
  return Object.fromEntries(CONTROLS.map((c, i) => [c, v[i]!])) as Settings;
};
const readingsOf = (vessel: Vessel): Readings => {
  const v = vessel.gauges();
  return Object.fromEntries(GAUGES.map((g, i) => [g, v[i]!])) as Record<Gauge, number>;
};

/** แป้นพิมพ์รวมกับคันโยก พวงมาลัย และแรงที่ระบบมีให้ใช้ */
function blend(k: Orders, { vessel, settings: s, helm, readings }: Captain): Orders {
  const [drive, lift] = vessel.force() as unknown as [number, number];
  return {
    thrust: (k.thrust || s.Throttle) * drive,
    strafe: clamp(k.strafe + s.SideFan) * drive,
    lift: clamp(k.lift + lift),
    yaw: clamp(k.yaw + helm),
    pitch: clamp(k.pitch + s.Trim * 0.4),
    boost: k.boost && readings.rpm > 300,
  };
}

/** คนในยาน นั่งหรือเดิน มอง และใช้มือกดของจริงในลำ */
export class Captain {
  readonly vessel: Vessel;
  /** ที่นั่ง 0 ถึง 3 ลบหนึ่งคือยืนเดินอยู่ */
  seat = 0;
  suit = -1;
  settings: Settings;
  readings: Readings;
  powered = true;
  /** พวงมาลัยที่มือหมุนอยู่ */
  helm = 0;
  private yaw = 0;
  private pitch = -0.12;
  private held: Part | null = null;
  private horn = false;
  private readonly sound = new Sound();
  private readonly touchable: Part[];
  private readonly at = new Vector3();

  constructor(
    private readonly plan: ShipPlan,
    private readonly model: ShipModel,
    private readonly notes: Notes,
  ) {
    this.vessel = new Vessel(Float32Array.from(plan.deck), flat(plan.blocks), flat(plan.doors));
    this.settings = settingsOf(this.vessel);
    this.readings = readingsOf(this.vessel);
    this.touchable = model.touchable;
    this.place();
  }

  /** บอกระบบว่าคนอยู่ห้องไหน สวมชุดหรือยัง */
  private tell(): void {
    const x = this.vessel.walk(0, 0, 0)[0]!;
    this.vessel.person(this.seat < 0 && this.room(x) === 1, this.suit >= 0);
  }

  /** ตั้งค่าช่องควบคุม ระบบไม่ยอมจะบอกเหตุผลบนจอ */
  command(c: Control, value: number): boolean {
    this.tell();
    const why = this.vessel.command(CONTROLS.indexOf(c), value);
    this.settings = settingsOf(this.vessel);
    if (why) this.notes.notice(REFUSALS[why] ?? "");
    return !why;
  }

  toggle(c: Control): void {
    this.sound.click();
    this.command(c, this.settings[c] > 0.5 ? 0 : 1);
  }

  /** รวมมือที่จับคันโยก พวงมาลัย กับแป้นพิมพ์ ให้เป็นคำสั่งขับเดียว ยืนอยู่แป้นใช้เดินแทน */
  orders(o: Orders, inside: boolean): Orders {
    const hands = !inside || this.seat >= 0;
    return blend(hands ? o : { ...o, thrust: 0, strafe: 0, lift: 0, yaw: 0, pitch: 0, boost: false }, this);
  }

  /** เดินระบบหนึ่งจังหวะ `s` คือผลของยาน `walk` คือแป้นเดิน */
  step(dt: number, s: Float32Array, depth: number, orders: Orders, keys: Orders, inside: boolean): void {
    const thrust = orders.thrust;
    this.tell();
    const why = this.vessel.step(dt, Float32Array.from([depth, s[7]!, s[3]!, s[4]!, thrust, orders.boost ? 1 : 0]));
    if (why) this.notes.notice(REFUSALS[why] ?? "");
    this.settings = settingsOf(this.vessel);
    this.readings = readingsOf(this.vessel);
    this.powered = this.readings.battery > 0.5 || this.readings.rpm > 60;
    const horn = this.settings.Horn > 0.5 && this.powered;
    if (horn !== this.horn) this.sound.blow((this.horn = horn));
    if (inside && this.seat < 0) this.walk(dt, keys);
    if (!this.held) this.helm *= Math.exp(-dt * 6);
    this.model.update(dt, this.readings, this.settings, this.powered, {
      helm: clamp(orders.yaw),
      pitch: clamp(orders.pitch),
      screw: s[6]!,
      thrust: clamp(keys.thrust && this.seat >= 0 ? keys.thrust : this.settings.Throttle),
      suit: this.suit,
    });
  }

  private walk(dt: number, k: Orders): void {
    const ahead = k.thrust;
    const side = clamp(k.strafe - k.yaw);
    const [c, n] = [Math.cos(this.yaw), Math.sin(this.yaw)];
    // หัวเรือคือ x ขวาคือ z มุมบวกคือหันซ้าย
    const out = this.vessel.walk(dt, ahead * c + side * n, -ahead * n + side * c);
    this.at.set(out[0]!, this.plan.floor + this.plan.stand, out[1]!);
  }

  private place(): void {
    if (this.seat < 0) return;
    const [x, z] = this.plan.seats[this.seat]!;
    this.at.set(x + 0.02, this.plan.floor + this.plan.sit, z);
    this.vessel.stand(x + 0.02, z > 0 ? 0.12 : -0.12);
  }

  /** นั่งที่นั่งนี้ ลบหนึ่งคือลุกขึ้นยืนกลางทางเดิน */
  sit(seat: number): void {
    if (seat < 0 && this.seat >= 0) {
      const [x] = this.plan.seats[this.seat]!;
      this.vessel.stand(Math.min(x, 1.7), 0);
    }
    this.seat = seat;
    [this.yaw, this.pitch] = seat < 0 ? [Math.PI, -0.08] : [0, -0.12];
    this.place();
    this.walk(0, { thrust: 0, strafe: 0, lift: 0, yaw: 0, pitch: 0, boost: false });
    this.place();
    this.notes.place(this.seat, this.suit >= 0);
  }

  /** หันหน้ามอง หน่วยเรเดียน นั่งอยู่หันได้ไม่รอบตัว */
  turn(dx: number, dy: number): void {
    const most = this.seat < 0 ? Infinity : 2.5;
    this.yaw = clamp(this.yaw + dx, -most, most);
    this.pitch = clamp(this.pitch + dy, -1.35, 1.35);
  }

  /** มองไปทางนี้ ใช้ตอนตรวจงาน */
  face(yaw: number, pitch: number): void {
    [this.yaw, this.pitch] = [yaw, pitch];
  }

  /** ตาอยู่ตรงไหน หันทางไหน ในโลก */
  look(camera: PerspectiveCamera): void {
    camera.position.copy(this.at).applyMatrix4(this.model.tilt.matrixWorld);
    camera.quaternion
      .copy(this.model.tilt.getWorldQuaternion(new Quaternion()))
      .multiply(new Quaternion().setFromEuler(new Euler(this.pitch, this.yaw - Math.PI / 2, 0, "YXZ")));
    camera.updateMatrixWorld();
  }

  private room(x: number): number {
    return x > this.plan.lock[1] ? 0 : x > this.plan.lock[0] ? 1 : 2;
  }

  find(camera: PerspectiveCamera, nx: number, ny: number): Part | null {
    return under(this.touchable, camera, nx, ny, this.seat, (x) => this.room(x) === this.room(this.at.x));
  }

  describe(p: Part | null): string {
    return nameOf(p, this.settings, this.suit);
  }

  /** เริ่มกด จับคันโยกหรือพวงมาลัยได้คืนจริง การลากต่อจากนี้คือการโยก */
  press(p: Part | null): boolean {
    this.held = p && (p.fixture.lever || p.fixture.helm) ? p : null;
    return this.held !== null;
  }

  pull(dx: number, dy: number): void {
    const f = this.held?.fixture;
    if (!f) return;
    if (f.helm) this.helm = clamp(this.helm - dx * 0.008);
    else if (f.control) {
      const v = clamp(this.settings[f.control] - dy * 0.0075);
      this.command(f.control, Math.abs(v) < 0.035 ? 0 : v);
    }
    this.notes.hover(this.describe(this.held));
  }

  release(): void {
    this.held = null;
  }

  /** กดแล้วปล่อยที่เดิม */
  tap(p: Part | null): void {
    if (!p) return;
    const f = p.fixture;
    if (f.seat !== undefined) this.sit(f.seat);
    else if (f.suit !== undefined) this.wear(this.suit < 0 ? f.suit : this.suit);
    else if (f.lever && f.control) this.command(f.control, 0);
    else if (f.control) this.toggle(f.control);
    this.notes.hover(this.describe(p));
  }

  /** สวมหรือถอดชุดดำน้ำ อยู่ในน้ำถอดไม่ได้ */
  wear(suit: number): void {
    if (this.suit >= 0 && this.readings.lock_water > 5 && this.room(this.at.x) === 1) {
      this.notes.notice("ระบายน้ำออกจากห้องก่อนถอดชุด");
      return;
    }
    this.sound.click();
    this.suit = this.suit >= 0 ? -1 : suit;
    this.notes.place(this.seat, this.suit >= 0);
  }

  /** ที่อยู่ของคนในลำ */
  get where(): { x: number; z: number; room: number } {
    return { x: this.at.x, z: this.at.z, room: this.room(this.at.x) };
  }

  /** น้ำในห้องท่วมถึงตา */
  get wet(): boolean {
    return this.room(this.at.x) === 1 && this.plan.floor + this.readings.lock_water * 0.0195 > this.at.y;
  }

  dispose(): void {
    this.vessel.free();
    this.sound.dispose();
    this.model.dispose();
  }
}
