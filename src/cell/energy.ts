/** ชิ้นไหนเกี่ยวกับพลังงานอย่างไรในเซลล์จริง โหมดมืดให้แสงตามตารางนี้เท่านั้น */
export type Role = "atp" | "gtp" | "maker" | "electron" | "carrier";

/** สีของกระแส เรียงตามเลขที่การ์ดจอใช้ */
export const HUES = ["#ffb347", "#4cc3ff", "#d58bff", "#9dff6a", "#ffd9a0"] as const;
const [AMBER, BLUE, VIOLET, GREEN, STAR] = [0, 1, 2, 3, 4];

export interface Power {
  role: Role;
  /** ความแรง 0 ถึง 1 เกินหนึ่งคือสว่างเป็นพิเศษ */
  level: number;
  hue: number;
}

const p = (role: Role, level: number, hue: number): Power => ({ role, level, hue });

const TABLE: Record<string, Power> = {
  // สร้าง ATP กับสายส่งอิเล็กตรอน
  AtpStator: p("maker", 1, BLUE),
  AtpRotor: p("maker", 1.2, BLUE),
  Respirasome: p("electron", 1, BLUE),
  CytC: p("electron", 1.3, BLUE),
  Crista: p("electron", 0.3, BLUE),
  Carrier: p("carrier", 0.35, BLUE),
  KrebsBase: p("electron", 0.7, AMBER),
  KrebsSun: p("electron", 0.8, AMBER),
  KrebsCog: p("electron", 0.8, AMBER),
  Glycolysis: p("maker", 0.6, AMBER),
  Atp: p("carrier", 1.4, AMBER),
  Adp: p("carrier", 0.15, AMBER),
  // นิวเคลียส ถอดรหัส คลายเกลียว ตัดต่อ และประกอบไรโบโซม
  Polymerase: p("atp", 1.3, VIOLET),
  Transcription: p("atp", 0.9, VIOLET),
  UnwindCog: p("atp", 1, VIOLET),
  Spliceosome: p("atp", 1, VIOLET),
  Nucleosome: p("atp", 0.28, VIOLET),
  NucleolusFrame: p("atp", 0.8, STAR),
  CoreCog0: p("atp", 0.9, STAR),
  CoreCog1: p("atp", 0.9, STAR),
  CoreCog2: p("atp", 0.9, STAR),
  CoreCog3: p("atp", 0.9, STAR),
  CoreCog4: p("atp", 0.9, STAR),
  CorePinion: p("atp", 0.8, STAR),
  OrbitCog0: p("atp", 0.9, STAR),
  OrbitCog1: p("atp", 0.9, STAR),
  Pore: p("gtp", 1.1, STAR),
  PoreGear: p("gtp", 1.7, STAR),
  Importin: p("gtp", 0.7, STAR),
  LaminaNode: p("atp", 0.35, VIOLET),
  // สร้าง พับ ย่อย และขนส่งโปรตีน
  Ribosome: p("gtp", 0.75, AMBER),
  PolysomeLow: p("gtp", 0.9, AMBER),
  Trna: p("atp", 0.3, AMBER),
  Translocon: p("gtp", 0.4, AMBER),
  Chaperonin: p("atp", 0.5, GREEN),
  Proteasome: p("atp", 0.6, VIOLET),
  CopCage: p("gtp", 0.4, AMBER),
  GlycoArm: p("atp", 0.5, AMBER),
  GolgiStuds: p("atp", 0.35, AMBER),
  LipidPress: p("atp", 0.5, AMBER),
  Movement0: p("atp", 0.3, AMBER),
  Movement1: p("atp", 0.3, AMBER),
  Movement2: p("atp", 0.3, AMBER),
  Movement3: p("atp", 0.3, AMBER),
  // ปั๊มกับประตูที่ใช้พลังงาน
  SodiumPump: p("atp", 1.2, AMBER),
  VStator: p("atp", 1, GREEN),
  TomTim: p("atp", 0.6, AMBER),
  TomCog: p("atp", 0.9, AMBER),
  PexGate: p("atp", 0.6, AMBER),
  InsulinReceptor: p("atp", 0.6, AMBER),
  Gpcr: p("gtp", 0.5, VIOLET),
  Pit3: p("gtp", 0.35, AMBER),
  CoatedVesicle: p("atp", 0.3, AMBER),
  // โครงร่างที่เคลื่อนไหว
  Walker: p("atp", 1.1, AMBER),
  Myosin: p("atp", 1.1, AMBER),
  Actin: p("atp", 0.14, AMBER),
  Rail: p("gtp", 0.1, BLUE),
  GammaRing: p("gtp", 0.4, BLUE),
  Spectrin: p("atp", 0.12, VIOLET),
  // เพลาพากำลังจากศูนย์กลางไปทุกออร์แกเนลล์ เห็นเป็นเส้นไฟวิ่งในความมืด
  DriveCrown: p("carrier", 0.9, AMBER),
  DriveShaft: p("carrier", 0.75, AMBER),
  BevelGear: p("carrier", 0.9, AMBER),
  LinkShaft: p("carrier", 0.5, AMBER),
};

export const powerOf = (kind: string): Power | undefined => TABLE[kind];

/** คำบอกบนหน้าแยกชิ้น */
export const ROLE: Record<Role, string> = {
  atp: "ใช้ ATP",
  gtp: "ใช้ GTP ซึ่งให้พลังงานเท่ากับ ATP",
  maker: "สร้าง ATP",
  electron: "มีอิเล็กตรอนไหลผ่าน",
  carrier: "พาพลังงาน",
};
