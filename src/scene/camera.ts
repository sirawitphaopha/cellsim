import { PerspectiveCamera, Vector3 } from "three";

const smooth = (t: number): number => {
  const k = Math.min(1, Math.max(0, t));
  return k * k * (3 - 2 * k);
};

export interface Orbit {
  center: Vector3;
  near: number;
  far: number;
  low: number;
  high: number;
  /** รัศมีของผิวที่เงยมองได้เมื่อเข้าใกล้ ศูนย์คือมองจุดกลางตลอด */
  skim: number;
  /** รัศมีที่กล้องห้ามเลย ศูนย์คือไม่จำกัด */
  cage: number;
  /** รัศมีที่กล้องห้ามต่ำกว่า กันทะลุเข้าไปในเซลล์ */
  floor: number;
  /** เลื่อนมุมมองออกจากจุดกลางได้ไกลสุด */
  roam: number;
}

export interface Pose {
  pos: Vector3;
  look: Vector3;
  up?: Vector3;
}

/** กล้องหมุนรอบจุดเดียว เลื่อนนุ่ม และบินไปท่าใหม่ได้ */
export class CameraRig {
  readonly camera = new PerspectiveCamera(42, 1, 0.05, 160);
  orbit: Orbit;
  private readonly want = { theta: 0, phi: 1.3, dist: 30 };
  private readonly now = { theta: 0, phi: 1.3, dist: 30 };
  private hold: Pose | null = null;
  private readonly shift = new Vector3();
  private readonly shiftNow = new Vector3();
  private readonly from = { pos: new Vector3(), look: new Vector3(), up: new Vector3(0, 1, 0) };
  private readonly look = new Vector3();
  private blend = 1;
  private span = 1;

  constructor(orbit: Orbit) {
    this.orbit = orbit;
  }

  get zoom(): number {
    return (this.orbit.far - this.want.dist) / (this.orbit.far - this.orbit.near);
  }

  set zoom(v: number) {
    const k = Math.min(1, Math.max(0, v));
    this.want.dist = this.orbit.far + (this.orbit.near - this.orbit.far) * k;
  }

  /** ทิศจากจุดกลางไปหากล้อง */
  get direction(): Vector3 {
    return this.camera.position.clone().sub(this.orbit.center).normalize();
  }

  drag(dx: number, dy: number): void {
    // ใกล้แล้วหมุนช้าลง ไม่งั้นผิวเซลล์วิ่งเร็วเกินตาตาม
    const slow = 0.35 + 0.65 * (this.orbit.skim ? Math.min(1, (this.want.dist - this.orbit.skim) / 14) : 1);
    this.want.theta -= dx * 0.0052 * slow;
    this.want.phi = Math.min(this.orbit.high, Math.max(this.orbit.low, this.want.phi - dy * 0.0044 * slow));
  }

  /** เลื่อนมุมมองไปข้าง ๆ โดยไม่หมุน ใกล้แล้วเลื่อนละเอียดขึ้น */
  slide(dx: number, dy: number): void {
    const k = Math.max(0.6, this.want.dist - this.orbit.skim) * 0.0016;
    const e = this.camera.matrixWorld.elements;
    const right = new Vector3(e[0], e[1], e[2]);
    const up = new Vector3(e[4], e[5], e[6]);
    this.shift
      .addScaledVector(right, -dx * k)
      .addScaledVector(up, dy * k)
      .clampLength(0, this.orbit.roam);
  }

  /** กลับมามองจุดกลาง */
  recentre(): void {
    this.shift.set(0, 0, 0);
  }

  aim(theta: number, phi: number, dist: number, instant = false): void {
    Object.assign(this.want, { theta, phi, dist });
    if (instant) {
      Object.assign(this.now, this.want);
      this.shift.set(0, 0, 0);
      this.shiftNow.set(0, 0, 0);
    }
  }

  /** เริ่มบินจากท่าปัจจุบันไปท่าที่ตั้งไว้ */
  glide(seconds: number): void {
    this.from.pos.copy(this.camera.position);
    this.from.look.copy(this.look);
    this.from.up.copy(this.camera.up);
    this.blend = 0;
    this.span = matchMedia("(prefers-reduced-motion: reduce)").matches ? 0.01 : seconds;
  }

  /** ค้างที่ท่าหนึ่ง ใส่ null เพื่อกลับไปหมุนรอบจุดกลาง */
  pin(pose: Pose | null): void {
    this.hold = pose;
  }

  update(dt: number): void {
    const k = 1 - Math.exp(-dt * 7);
    this.now.theta += (this.want.theta - this.now.theta) * k;
    this.now.phi += (this.want.phi - this.now.phi) * k;
    this.now.dist += (this.want.dist - this.now.dist) * k;
    this.shiftNow.lerp(this.shift, k);
    const pos = new Vector3();
    const look = new Vector3();
    const up = new Vector3(0, 1, 0);
    if (this.hold) {
      if (this.hold.up) up.copy(this.hold.up);
      pos.copy(this.hold.pos);
      look.copy(this.hold.look);
    } else {
      this.pose(pos, look);
    }
    if (this.blend < 1) {
      this.blend = Math.min(1, this.blend + dt / this.span);
      const t = smooth(this.blend);
      pos.lerpVectors(this.from.pos, pos, t);
      look.lerpVectors(this.from.look, look, t);
      up.lerpVectors(this.from.up, up, t).normalize();
    }
    this.camera.position.copy(pos);
    this.look.copy(look);
    this.camera.up.copy(up);
    this.camera.lookAt(look);
  }

  private pose(pos: Vector3, look: Vector3): void {
    const { theta, phi } = this.now;
    const { center, skim, cage, floor } = this.orbit;
    const dir = new Vector3(Math.sin(phi) * Math.sin(theta), Math.cos(phi), Math.sin(phi) * Math.cos(theta));
    pos.copy(center).addScaledVector(dir, this.now.dist);
    if (cage && pos.length() > cage) {
      // กล้องชนผนังเซลล์ เลื่อนกลับตามแนวเดิมจนพอดี
      const b = center.dot(dir);
      const reach = -b + Math.sqrt(Math.max(0, b * b - center.lengthSq() + cage * cage));
      pos.copy(center).addScaledVector(dir, reach);
    }
    look.copy(center);
    if (skim) {
      // ใกล้ผิวแล้วเงยขึ้นตามแนวผิว เห็นตัวรับยืนเรียงไปถึงขอบโค้งของเซลล์
      const t = smooth((skim + 9 - this.now.dist) / 5.8);
      const up = new Vector3(0, 1, 0).addScaledVector(dir, -dir.y).normalize();
      look.addScaledVector(dir, skim * 0.92 * t).addScaledVector(up, 4.6 * t);
    }
    pos.add(this.shiftNow);
    look.add(this.shiftNow);
    if (floor && pos.length() < floor) pos.setLength(floor);
    if (cage && pos.length() > cage) pos.setLength(cage);
  }

  resize(w: number, h: number): void {
    this.camera.aspect = w / Math.max(1, h);
    this.camera.updateProjectionMatrix();
  }
}
