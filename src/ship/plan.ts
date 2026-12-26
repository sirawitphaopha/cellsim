import type { Control, Gauge } from "./controls.ts";

export interface Move {
  /** `control:ชื่อ` `gauge:ชื่อ` `helm` หรือ `pitch` */
  by: string;
  how: "turn" | "slide" | "stretch";
  axis: "x" | "y" | "z";
  from: number;
  to: number;
}

/** ชิ้นหนึ่งที่ติดอยู่ในลำ แกนของการขยับเป็นแกนของตัวปั้น ด้านบนคือ z */
export interface Fixture {
  kind: string;
  at: [number, number, number];
  turn: [number, number, number, number];
  scale?: number;
  control?: Control;
  lever?: boolean;
  /** สว่างตามช่องควบคุมนี้ */
  lit?: Control;
  move?: Move;
  dial?: number;
  sonar?: number;
  seat?: number;
  suit?: number;
  helm?: boolean;
  /** ใบพัด อัตราเทียบใบพัดหลัก */
  spin?: number;
  /** หมุนตามเพลาเครื่อง */
  crank?: number;
  /** กระเดื่องวาล์ว ระยะแกว่งกับจังหวะ */
  rock?: [number, number];
  /** ผิวน้ำ ความยาวห้อง ระดับพื้น รัศมีห้อง */
  water?: [number, number, number];
  chain?: string;
  link?: number;
  length?: number;
}

export interface Dial {
  gauge: Gauge;
  title: string;
  unit: string;
  min: number;
  max: number;
  step: number;
  at: [number, number, number];
  turn: [number, number, number, number];
  r: number;
  warn?: [number, number];
}

export interface Plate {
  text: string;
  at: [number, number, number];
  turn: [number, number, number, number];
  h: number;
}

export interface ShipPlan {
  fixtures: Fixture[];
  dials: Dial[];
  labels: Plate[];
  blocks: number[][];
  doors: number[][];
  deck: number[];
  /** ช่วง x ของห้องปรับแรงดัน */
  lock: [number, number];
  floor: number;
  sit: number;
  stand: number;
  seats: [number, number][];
  /** แผนที่บนโต๊ะ ครึ่งกว้างกับครึ่งสูง */
  chart: { at: [number, number, number]; turn: [number, number, number, number]; w: number; h: number };
  /** หน้าต่างกลม ตำแหน่งตามยาว กับทิศแนวตั้งและแนวขวาง */
  ports: [number, number, number][];
}

export async function loadPlan(): Promise<ShipPlan> {
  const r = await fetch(`${import.meta.env.BASE_URL}models/ship.json`);
  if (!r.ok) throw new Error(`โหลดผังยานไม่ได้ รหัส ${r.status}`);
  return (await r.json()) as ShipPlan;
}

/** แบบโมเดลทั้งหมดที่ยานใช้ */
export const kindsOf = (p: ShipPlan): string[] => [...new Set(p.fixtures.map((f) => f.kind).filter(Boolean))];
