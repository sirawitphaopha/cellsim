import { useSyncExternalStore } from "react";
import type { Ligand, PartId } from "./catalog.ts";

export type Phase = "loading" | "error" | "outside" | "gate" | "journey" | "inside";

export interface State {
  phase: Phase;
  /** ความใกล้ 0 ไกลสุด 1 ใกล้สุด */
  zoom: number;
  /** ชื่อของสิ่งที่เมาส์ชี้หรือมือจับอยู่ */
  hover: string;
  /** ผลของการพาโมเลกุลเข้าช่อง */
  notice: string;
  selected: PartId | null;
  found: readonly PartId[];
  album: boolean;
  /** โมเลกุลที่เลือกผิดล่าสุดที่ประตู */
  wrong: Ligand | null;
  /** คำบรรยายระหว่างเดินทางเข้าเซลล์ */
  caption: string;
  roofOpen: boolean;
  oxygen: number;
  fuel: number;
  gradient: number;
  atp: number;
}

const KEY = "cell-world.found.v1";

function loadFound(): PartId[] {
  try {
    const v: unknown = JSON.parse(localStorage.getItem(KEY) ?? "[]");
    return Array.isArray(v) ? v.filter((x): x is PartId => typeof x === "string") : [];
  } catch {
    return [];
  }
}

let state: State = {
  phase: "loading",
  zoom: 0,
  hover: "",
  notice: "",
  selected: null,
  found: loadFound(),
  album: false,
  wrong: null,
  caption: "",
  roofOpen: false,
  oxygen: 0,
  fuel: 0,
  gradient: 0,
  atp: 0,
};

const listeners = new Set<() => void>();

export const getState = (): State => state;

/** แก้เฉพาะช่องที่เปลี่ยนจริง ฉากเรียกทุกเฟรมได้โดยหน้าจอไม่วาดใหม่เปล่า ๆ */
export function setState(patch: Partial<State>): void {
  const keys = Object.keys(patch) as (keyof State)[];
  if (keys.every((k) => Object.is(state[k], patch[k]))) return;
  state = { ...state, ...patch };
  for (const l of listeners) l();
}

/** เปิดข้อมูลของชิ้นหนึ่ง และเก็บลงสมุดถ้ายังไม่เคยเจอ */
export function discover(id: PartId, open = true): void {
  if (!state.found.includes(id)) {
    const found = [...state.found, id];
    setState({ found });
    try {
      localStorage.setItem(KEY, JSON.stringify(found));
    } catch {
      // เครื่องที่ปิดที่เก็บข้อมูลไว้ ยังเล่นได้ แค่จำข้ามรอบไม่ได้
    }
  }
  if (open) setState({ selected: id, album: false });
}

const subscribe = (l: () => void): (() => void) => {
  listeners.add(l);
  return () => listeners.delete(l);
};

export function useGame<T>(pick: (s: State) => T): T {
  return useSyncExternalStore(subscribe, () => pick(state));
}
