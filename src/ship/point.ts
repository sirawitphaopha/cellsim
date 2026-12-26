import { type PerspectiveCamera, Raycaster, Vector2, Vector3 } from "three";
import { ABOUT, LEVERS, type Settings } from "./controls.ts";
import type { Part } from "./model.ts";

const REACH = 3.2;
const ray = new Raycaster();
const eye = new Vector3();

/** ของที่อยู่ใต้เมาส์ ชิ้นเล็กมาก่อนชิ้นใหญ่ที่อยู่ข้างหลัง */
export function under(
  touchable: readonly Part[],
  camera: PerspectiveCamera,
  nx: number,
  ny: number,
  seat: number,
  sameRoom: (x: number) => boolean,
): Part | null {
  ray.setFromCamera(new Vector2(nx, ny), camera);
  const { origin, direction } = ray.ray;
  let best: Part | null = null;
  let least = Infinity;
  for (const p of touchable) {
    const f = p.fixture;
    if (!p.mount.visible || f.chain || (f.seat !== undefined && f.seat === seat)) continue;
    eye.copy(p.heart).applyMatrix4(p.inner.matrixWorld);
    const big = p.reach > 0.3;
    const door = f.kind.includes("Leaf");
    if (!door && !sameRoom(f.at[0])) continue;
    const along = eye.clone().sub(origin).dot(direction);
    if (along < 0.05 || along > REACH) continue;
    const off = ray.ray.distanceToPoint(eye);
    const r = big ? p.reach * 0.55 : Math.max(p.reach * 1.05, 0.012 + along * 0.011);
    if (off > r) continue;
    const score = (big ? 10 : 0) + off / r + along * 0.2;
    if (score < least) [best, least] = [p, score];
  }
  return best;
}

/** ชื่อกับสถานะของชิ้นที่ชี้ */
export function nameOf(p: Part | null, settings: Settings, suit: number): string {
  if (!p) return "";
  const f = p.fixture;
  if (f.helm) return "พวงมาลัย ลากซ้ายขวาเพื่อเลี้ยว";
  if (f.seat !== undefined) return `ที่นั่ง${f.seat < 2 ? "หน้า" : "หลัง"}${f.seat % 2 ? "ขวา" : "ซ้าย"} กดเพื่อนั่ง`;
  if (f.suit !== undefined) return suit < 0 ? "ชุดดำน้ำ กดเพื่อสวม" : "ชุดดำน้ำ ถอดชุดที่สวมอยู่ก่อน";
  const c = f.control!;
  const { name, does } = ABOUT[c];
  if (LEVERS.has(c)) return `${name} ${Math.round(settings[c] * 100)}% ${does} ลากขึ้นลงเพื่อโยก`;
  return `${name} ${settings[c] > 0.5 ? "เปิดอยู่" : "ปิดอยู่"} ${does}`;
}
