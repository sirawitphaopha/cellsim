import { Vector3 } from "three";
import type { Sight } from "../cell/atlas.ts";
import { setHud } from "./hud.ts";
import type { World } from "./load.ts";

/** ที่ที่ไปได้ทันทีจากรายการ */
export interface Stop {
  name: string;
  at: number[];
  look: number[];
}

/** จุดเทียบของแต่ละออร์แกเนลล์ ตัวแรกของแต่ละชนิด กับจุดที่ผิวเซลล์ */
export function stopsOf(world: World): Stop[] {
  const stop = (s: Sight): Stop => {
    const far = s.reach + (s.id === "mito" ? 8 : Math.min(28, 9 + s.reach * 0.45));
    return { name: s.name, at: s.at.map((v, k) => v + s.view[k]! * far), look: s.at };
  };
  const seen = new Set<string>();
  const list = world.sights.filter((s) => !seen.has(s.id) && seen.add(s.id)).map(stop);
  const out = new Vector3(0.62, 0.2, 0.76).normalize();
  const on = (r: number): number[] => out.clone().multiplyScalar(r).toArray();
  return [
    ...list,
    { name: "ผิวเยื่อด้านใน", at: on(world.wall - 9), look: on(world.wall) },
    { name: "ผิวเยื่อด้านนอก", at: on(world.wall + 8), look: on(world.wall) },
    { name: "นอกเซลล์", at: on(world.wall + 38), look: [0, 0, 0] },
  ];
}

/** ป้ายชื่อของสิ่งที่อยู่ใกล้ยาน */
export function describe(world: World, here: Vector3, speed: number): void {
  let best: Sight | null = null;
  let gap = 24;
  for (const v of world.sights) {
    const d = Math.hypot(v.at[0] - here.x, v.at[1] - here.y, v.at[2] - here.z) - v.reach;
    // ของที่ซ้อนอยู่ข้างในมาก่อนของใหญ่ที่ครอบอยู่
    if (d < gap && (d > 0 || !best || v.reach < best.reach)) [best, gap] = [v, Math.max(0, d)];
  }
  const skin = here.length() - world.wall;
  const edge = Math.abs(skin) < Math.min(14, gap);
  setHud({
    speed: Math.round(speed * 10) / 10,
    near: edge ? "เยื่อหุ้มเซลล์" : (best?.name ?? ""),
    size: edge ? "ไขมันสองชั้นกับโปรตีนบนเยื่อ ขยาย 4 เท่าจากสเกลของโลก" : (best?.size ?? ""),
    part: edge ? "Phospholipid" : (best?.id ?? ""),
    gap: Math.round(edge ? Math.abs(skin) : gap),
    outside: skin > 0,
  });
}
