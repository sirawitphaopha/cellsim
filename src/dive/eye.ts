import { type Object3D, type PerspectiveCamera, Vector3 } from "three";
import { detail } from "../cell/material.ts";

/** กล้องตามหลังยาน กับมุมมองตาตอนอยู่ในลำ */
export class Eye {
  distance = 17;
  /** มุมมองตาตอนอยู่ในยาน องศา */
  sight = 72;
  readonly want = new Vector3();
  readonly aim = new Vector3();
  private readonly ahead = new Vector3();

  constructor(
    private readonly camera: PerspectiveCamera,
    private readonly ship: Object3D,
  ) {}

  /** ข้างในซูมสายตาเข้าไปอ่านหน้าปัด ข้างนอกเลื่อนกล้องเข้าออก */
  zoom(k: number, inside: boolean): void {
    if (inside) this.sight = Math.max(16, Math.min(80, this.sight * (1 + k)));
    else this.distance = Math.max(8, Math.min(70, this.distance * (1 + k)));
  }

  /** ตั้งเลนส์ให้ตรงกับที่ที่มองอยู่ คืนค่าเดิมกลับไป */
  lens(inside: boolean): boolean {
    const fov = inside ? this.sight : 60;
    if (this.camera.fov !== fov) {
      this.camera.fov = fov;
      this.camera.updateProjectionMatrix();
    }
    return inside;
  }

  /** จุดที่กล้องตามหลังยานควรอยู่ */
  goal(): void {
    const at = this.ship.position;
    this.ahead.set(1, 0, 0).transformDirection(this.ship.matrixWorld);
    this.want.copy(at).addScaledVector(this.ahead, -this.distance);
    this.want.y += this.distance * 0.42;
    this.aim.copy(at).addScaledVector(this.ahead, 5);
  }

  follow(ease: number): void {
    this.goal();
    this.camera.position.lerp(this.want, ease);
    this.camera.lookAt(this.aim);
  }
}

/** วัดเวลาต่อเฟรม โหมดเน้นลื่นลดระยะเห็นรายละเอียดเมื่อวาดไม่ทัน */
export class Pace {
  /** เฉลี่ย มิลลิวินาที */
  ms = 16;
  private slow = 0;

  constructor(private readonly relax: () => void) {}

  health(raw: number, smooth: boolean): void {
    if (raw > 400) return;
    this.ms += (raw - this.ms) * 0.05;
    if (!smooth) return;
    // วาดไม่ทันลดระยะเห็นรายละเอียดก่อน ยังไม่พอจึงลดความคม เหลือแรงค่อยเพิ่มคืน
    this.slow = this.ms > 30 ? this.slow + 1 : this.ms < 19 ? this.slow - 1 : 0;
    if (this.slow > 20) {
      this.slow = 0;
      if (detail.value > 0.38) detail.value -= 0.08;
      else this.relax();
    } else if (this.slow < -90) {
      this.slow = 0;
      detail.value = Math.min(1, detail.value + 0.05);
    }
  }
}
