import type { KindData } from "./swarm.ts";

export type Block = [first: number, count: number];

export interface Sight {
  id: string;
  name: string;
  size: string;
  at: [number, number, number];
  reach: number;
  /** ทิศที่ยานควรมองเข้ามา */
  view: [number, number, number];
}

export interface Atlas {
  wall: number;
  edge: number;
  start: [number, number, number];
  look: [number, number, number];
  nucleus: number[];
  /** ขยายจากหน่วยที่ปั้นกี่เท่า */
  grow: number;
  /** ช่วงแถวในไฟล์ที่วางของ แถวแรกกับจำนวน */
  kinds: Record<string, KindData & { at: Block }>;
  /** ออร์แกเนลล์ที่มีหลายลำ ชิ้นส่วนชุดเดียววางซ้ำทุกลำ */
  groups: { id: string; parts: Record<string, Block>; at: Block }[];
  /** ของที่ประกอบเป็นออร์แกเนลล์แต่ละตัว */
  scopes: Record<string, Record<string, Block>>;
  tally: Record<string, number>;
  solids: number[];
  sights: Sight[];
}

const base = `${import.meta.env.BASE_URL}models/`;

async function grab(url: string): Promise<Response> {
  const r = await fetch(url);
  if (!r.ok) throw new Error(`โหลด ${url} ไม่ได้ รหัส ${r.status}`);
  return r;
}

export async function loadAtlas<T extends Atlas>(): Promise<{ atlas: T; places: Float32Array }> {
  const [atlas, places] = await Promise.all([
    grab(`${base}dive.json`).then((r) => r.json() as Promise<T>),
    grab(`${base}dive.bin`).then(async (r) => new Float32Array(await r.arrayBuffer())),
  ]);
  return { atlas, places };
}

/** ชื่อชิ้นส่วนย่อยของทุกแบบ */
export type Names = Record<string, { words: [name: string, material: string][]; index: number[] }>;

export const loadNames = (): Promise<Names> => grab(`${base}names.json`).then((r) => r.json() as Promise<Names>);
