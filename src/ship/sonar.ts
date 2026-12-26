import { CanvasTexture, SRGBColorSpace } from "three";
import type { Sight } from "../cell/atlas.ts";

const N = 320;
const RANGE = 120;

/** จอโซนาร์ จุดเขียวคือออร์แกเนลล์จริงรอบยานในระยะ 120 เมตร ด้านบนของจอคือหัวเรือ */
export class Sonar {
  readonly map: CanvasTexture;
  private readonly g: CanvasRenderingContext2D;
  private sweep = 0;
  /** จำนวนจุดที่เห็นรอบล่าสุด */
  seen = 0;

  constructor(private readonly sights: readonly Sight[]) {
    const c = document.createElement("canvas");
    c.width = c.height = N;
    this.g = c.getContext("2d")!;
    this.map = new CanvasTexture(c);
    this.map.colorSpace = SRGBColorSpace;
  }

  draw(dt: number, on: boolean, x: number, y: number, z: number, yaw: number): void {
    const { g } = this;
    const c = N / 2;
    g.fillStyle = on ? "#04140c" : "#10110f";
    g.fillRect(0, 0, N, N);
    this.seen = 0;
    this.map.needsUpdate = true;
    if (!on) return;
    this.sweep = (this.sweep + dt * 1.6) % (Math.PI * 2);
    g.strokeStyle = "rgba(90, 230, 130, 0.45)";
    g.lineWidth = 2;
    for (const r of [0.33, 0.66, 0.98]) {
      g.beginPath();
      g.arc(c, c, r * c, 0, 7);
      g.stroke();
    }
    g.beginPath();
    g.moveTo(c, 0);
    g.lineTo(c, N);
    g.moveTo(0, c);
    g.lineTo(N, c);
    g.stroke();
    // แสงกวาดจางตามหลัง
    for (let i = 0; i < 26; i++) {
      const a = this.sweep - i * 0.03;
      g.strokeStyle = `rgba(120, 255, 150, ${0.5 * (1 - i / 26)})`;
      g.lineWidth = 5;
      g.beginPath();
      g.moveTo(c, c);
      g.lineTo(c + Math.sin(a) * c, c - Math.cos(a) * c);
      g.stroke();
    }
    const [cos, sin] = [Math.cos(yaw), Math.sin(yaw)];
    for (const s of this.sights) {
      const [dx, dy, dz] = [s.at[0] - x, s.at[1] - y, s.at[2] - z];
      const far = Math.hypot(dx, dy, dz) - s.reach;
      if (far > RANGE) continue;
      // ไปข้างหน้ากับไปทางขวาของยาน
      const ahead = dx * cos - dz * sin;
      const right = dx * sin + dz * cos;
      const bearing = Math.atan2(right, ahead);
      const d = Math.max(0.04, Math.min(0.96, far / RANGE));
      const age = (this.sweep - bearing + Math.PI * 6) % (Math.PI * 2);
      g.fillStyle = `rgba(150, 255, 170, ${0.25 + 0.75 * (1 - age / (Math.PI * 2))})`;
      g.beginPath();
      g.arc(
        c + Math.sin(bearing) * d * c,
        c - Math.cos(bearing) * d * c,
        Math.max(3, Math.min(13, s.reach * 0.34)),
        0,
        7,
      );
      g.fill();
      this.seen++;
    }
  }
}
