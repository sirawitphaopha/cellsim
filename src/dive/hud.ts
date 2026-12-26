import { useSyncExternalStore } from "react";
import type { Readings, Settings } from "../ship/controls.ts";

export interface Hud {
  phase: "loading" | "ready" | "error";
  /** โหลดโมเดลไปแล้วเท่าไร 0 ถึง 1 */
  loaded: number;
  /** ลดรายละเอียดเองเมื่อเครื่องวาดไม่ทัน ปิดอยู่คือละเอียดสุดเสมอ */
  smooth: boolean;
  /** ชื่อกับขนาดของออร์แกเนลล์ที่อยู่ใกล้ยาน */
  near: string;
  size: string;
  /** รหัสหน้าแยกของชิ้นที่อยู่ใกล้ */
  part: string;
  outside: boolean;
  /** ระยะถึงผิวของมันโดยประมาณ เมตร */
  gap: number;
  /** ความเร็ว ทศนิยมหนึ่งตำแหน่ง เมตรต่อวินาที */
  speed: number;
  /** อยู่ในยาน */
  cockpit: boolean;
  /** ที่นั่ง 0 ถึง 3 ลบหนึ่งคือยืนเดิน */
  seat: number;
  suited: boolean;
  /** ตาอยู่ใต้น้ำในห้องปรับแรงดัน */
  wet: boolean;
  /** ชื่อของที่ชี้อยู่ในลำ */
  hover: string;
  /** ข้อความจากระบบยาน หายเอง */
  notice: string;
  /** เปิดแผงควบคุมแบบรายการ */
  panel: boolean;
  /** ค่าล่าสุดของทุกปุ่มและหน้าปัด มีเมื่อเปิดแผง */
  ship: { settings: Settings; readings: Readings } | null;
  lamp: boolean;
  /** ความมืด แสงมีเฉพาะที่พลังงานไหลผ่าน */
  night: boolean;
  help: boolean;
}

let state: Hud = {
  phase: "loading",
  loaded: 0,
  smooth: false,
  near: "",
  size: "",
  part: "",
  outside: false,
  gap: 0,
  speed: 0,
  cockpit: false,
  seat: 0,
  suited: false,
  wet: false,
  hover: "",
  notice: "",
  panel: false,
  ship: null,
  lamp: true,
  night: false,
  help: true,
};
const listeners = new Set<() => void>();

export const getHud = (): Hud => state;

export function setHud(patch: Partial<Hud>): void {
  const keys = Object.keys(patch) as (keyof Hud)[];
  if (keys.every((k) => state[k] === patch[k])) return;
  state = { ...state, ...patch };
  for (const l of listeners) l();
}

function subscribe(l: () => void): () => void {
  listeners.add(l);
  return () => listeners.delete(l);
}

export function useHud<T>(pick: (s: Hud) => T): T {
  return useSyncExternalStore(subscribe, () => pick(state));
}
