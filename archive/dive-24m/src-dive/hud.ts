import { useSyncExternalStore } from "react";

export interface Hud {
  phase: "loading" | "ready" | "error";
  /** ชื่อกับขนาดของออร์แกเนลล์ที่อยู่ใกล้ยาน */
  near: string;
  size: string;
  /** ระยะถึงผิวของมันโดยประมาณ เมตร */
  gap: number;
  /** ความเร็ว ทศนิยมหนึ่งตำแหน่ง เมตรต่อวินาที */
  speed: number;
  cockpit: boolean;
  lamp: boolean;
  help: boolean;
}

let state: Hud = {
  phase: "loading",
  near: "",
  size: "",
  gap: 0,
  speed: 0,
  cockpit: false,
  lamp: true,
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
