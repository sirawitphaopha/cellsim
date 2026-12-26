import { BufferAttribute, BufferGeometry, CanvasTexture, Matrix4, Quaternion, SRGBColorSpace, Vector3 } from "three";
import type { Sight } from "../cell/atlas.ts";
import type { Dial, Plate, ShipPlan } from "./plan.ts";

const SIZE = 4096;
const FACE = 512;

/** มุมเข็มจากค่าบนหน้าปัด เรเดียนทวนเข็มนาฬิกา เข็มทิศหมุนรอบเต็มวง */
export function needle(d: Dial, value: number): number {
  const t = Math.min(1.02, Math.max(-0.02, (value - d.min) / (d.max - d.min)));
  return d.gauge === "heading" ? -Math.PI * 2 * t : (0.75 - 1.5 * t) * Math.PI;
}

function drawDial(g: CanvasRenderingContext2D, d: Dial, x: number, y: number): void {
  const c = FACE / 2;
  g.save();
  g.translate(x + c, y + c);
  const paper = g.createRadialGradient(0, 0, 20, 0, 0, c);
  paper.addColorStop(0, "#fffaf0");
  paper.addColorStop(1, "#eadfc4");
  g.fillStyle = paper;
  g.fillRect(-c, -c, FACE, FACE);
  const at = (v: number): number => -needle(d, v) - Math.PI / 2;
  if (d.warn) {
    g.strokeStyle = "#c33a2c";
    g.lineWidth = 22;
    g.beginPath();
    g.arc(0, 0, 218, at(d.warn[0]), at(d.warn[1]));
    g.stroke();
  }
  const small = d.step / 5;
  g.strokeStyle = "#2b2622";
  g.fillStyle = "#2b2622";
  g.textAlign = "center";
  g.textBaseline = "middle";
  const count = Math.round((d.max - d.min) / small);
  for (let i = 0; i <= count; i++) {
    const v = d.min + i * small;
    const a = at(v);
    const big = i % 5 === 0;
    g.lineWidth = big ? 8 : 3;
    g.beginPath();
    g.moveTo(Math.cos(a) * 236, Math.sin(a) * 236);
    g.lineTo(Math.cos(a) * (big ? 198 : 214), Math.sin(a) * (big ? 198 : 214));
    g.stroke();
    if (!big || (d.gauge === "heading" && (i === count || v % 90))) continue;
    const text = d.gauge === "heading" ? "NESW"[v / 90]! : String(Math.round(v * 10) / 10);
    g.font = `600 ${text.length > 3 ? 48 : 60}px "Roboto Mono"`;
    g.fillText(text, Math.cos(a) * 154, Math.sin(a) * 154);
  }
  g.font = `700 ${d.title.length > 10 ? 34 : 42}px "Sarabun"`;
  g.fillText(d.title, 0, -66);
  g.font = '600 38px "Roboto Mono"';
  g.fillText(d.unit, 0, 78);
  g.restore();
}

/** แผ่นรูปสี่เหลี่ยมหลายแผ่นในผิวเดียว ใช้ภาพรวมแผ่นเดียวกัน */
class Sheet {
  private readonly p: number[] = [];
  private readonly n: number[] = [];
  private readonly t: number[] = [];

  add(
    at: number[],
    turn: number[],
    w: number,
    h: number,
    box: [number, number, number, number],
    lift: number,
    round = false,
  ): void {
    const m = new Matrix4().compose(
      new Vector3(...at),
      new Quaternion(...(turn as [number, number, number, number])),
      new Vector3(1, 1, 1),
    );
    const n = new Vector3(0, 1, 0).transformDirection(m);
    const [x, y, bw, bh] = box.map((v) => v / SIZE) as [number, number, number, number];
    const corner = (sx: number, sy: number): void => {
      new Vector3(sx * w, lift, -sy * h).applyMatrix4(m).toArray(this.p, this.p.length);
      n.toArray(this.n, this.n.length);
      this.t.push(x + ((sx + 1) / 2) * bw, 1 - (y + ((1 - sy) / 2) * bh));
    };
    if (round) {
      const n = 48;
      for (let i = 0; i < n; i++) {
        const [a, b] = [(i / n) * Math.PI * 2, ((i + 1) / n) * Math.PI * 2];
        corner(0, 0);
        corner(Math.cos(a), Math.sin(a));
        corner(Math.cos(b), Math.sin(b));
      }
      return;
    }
    for (const [sx, sy] of [
      [-1, -1],
      [1, -1],
      [1, 1],
      [-1, -1],
      [1, 1],
      [-1, 1],
    ] as const)
      corner(sx, sy);
  }

  done(): BufferGeometry {
    const g = new BufferGeometry();
    const count = this.p.length / 3;
    g.setAttribute("position", new BufferAttribute(new Float32Array(this.p), 3));
    g.setAttribute("normal", new BufferAttribute(new Float32Array(this.n), 3));
    g.setAttribute("uv", new BufferAttribute(new Float32Array(this.t), 2));
    g.setAttribute("color", new BufferAttribute(new Uint8Array(count * 4).fill(255), 4, true));
    const surf = new Uint8Array(count * 4);
    for (let i = 0; i < count; i++) surf.set([150, 0, 0, 0], i * 4);
    g.setAttribute("surf", new BufferAttribute(surf, 4, true));
    return g;
  }
}

/** หน้าปัดกับป้ายทั้งลำ วาดตัวหนังสือด้วยเบราว์เซอร์ สระไทยจึงไม่เพี้ยน */
export async function drawFaces(
  plan: ShipPlan,
  sights: readonly Sight[],
): Promise<{ map: CanvasTexture; dials: BufferGeometry; plates: BufferGeometry }> {
  await Promise.all([
    document.fonts.load('700 42px "Sarabun"', "ความลึก"),
    document.fonts.load('600 42px "Roboto Mono"', "0123"),
  ]);
  const canvas = document.createElement("canvas");
  canvas.width = canvas.height = SIZE;
  const g = canvas.getContext("2d")!;
  const [dials, plates] = [new Sheet(), new Sheet()];
  const wide = SIZE / FACE;
  plan.dials.forEach((d, i) => {
    const [x, y] = [(i % wide) * FACE, Math.floor(i / wide) * FACE];
    drawDial(g, d, x, y);
    // หน้าปัดเป็นวงกลม ตัวเรือนบังมุมไว้
    dials.add(d.at, d.turn, d.r * 0.99, d.r * 0.99, [x, y, FACE, FACE], d.r * 0.01, true);
  });
  let [x, y] = [0, Math.ceil(plan.dials.length / wide) * FACE];
  const tall = 96;
  for (const p of plan.labels) {
    g.font = '700 52px "Sarabun"';
    const w = Math.ceil(g.measureText(p.text).width) + 40;
    if (x + w > SIZE) [x, y] = [0, y + tall];
    plate(g, p, x, y, w, tall);
    const h = p.h;
    plates.add(p.at, p.turn, (h * w) / tall, h, [x, y, w, tall], 0.0004);
    x += w;
  }
  const [cw, ch] = [1536, 800];
  drawChart(g, sights, 0, SIZE - ch, cw, ch);
  plates.add(plan.chart.at, plan.chart.turn, plan.chart.w, plan.chart.h, [0, SIZE - ch, cw, ch], 0);
  const map = new CanvasTexture(canvas);
  map.colorSpace = SRGBColorSpace;
  map.anisotropy = 8;
  return { map, dials: dials.done(), plates: plates.done() };
}

/** แผนที่เซลล์มองจากด้านบน ตำแหน่งจริงของทุกออร์แกเนลล์ */
function drawChart(
  g: CanvasRenderingContext2D,
  sights: readonly Sight[],
  x: number,
  y: number,
  w: number,
  h: number,
): void {
  g.save();
  g.beginPath();
  g.rect(x, y, w, h);
  g.clip();
  g.fillStyle = "#f1e4c3";
  g.fillRect(x, y, w, h);
  const [cx, cy, k] = [x + w / 2, y + h / 2, h / 300];
  g.strokeStyle = "rgba(90, 60, 30, 0.22)";
  g.lineWidth = 2;
  for (let i = -6; i <= 6; i++) {
    g.beginPath();
    g.moveTo(cx + i * 40 * k, y);
    g.lineTo(cx + i * 40 * k, y + h);
    g.moveTo(x, cy + i * 40 * k);
    g.lineTo(x + w, cy + i * 40 * k);
    g.stroke();
  }
  g.strokeStyle = "#8a3b26";
  g.lineWidth = 7;
  g.beginPath();
  g.arc(cx, cy, 141.7 * k, 0, 7);
  g.stroke();
  const inks: Record<string, string> = {
    nucleus: "#7a5ca8",
    er: "#3c7f8c",
    ser: "#4f9a80",
    golgi: "#c9762f",
    mito: "#b8482d",
    lysosome: "#7f9a35",
    peroxisome: "#a58a2f",
    centrosome: "#3f6fa5",
  };
  const named = new Set<string>();
  g.textAlign = "center";
  g.textBaseline = "middle";
  for (const s of [...sights].sort((a, b) => b.reach - a.reach)) {
    const [px, py, r] = [cx + s.at[0] * k, cy + s.at[2] * k, Math.max(7, s.reach * k)];
    g.fillStyle = `${inks[s.id] ?? "#6b5a48"}55`;
    g.strokeStyle = inks[s.id] ?? "#6b5a48";
    g.lineWidth = 4;
    g.beginPath();
    g.arc(px, py, r, 0, 7);
    g.fill();
    g.stroke();
    if (named.has(s.id) || s.id === "nucleolus") continue;
    named.add(s.id);
    g.fillStyle = "#2f241a";
    g.font = '700 26px "Sarabun"';
    g.fillText(s.name, px, py + (s.reach > 20 ? r - 26 : r + 20));
  }
  g.fillStyle = "#2f241a";
  g.font = '700 40px "Sarabun"';
  g.textAlign = "left";
  g.fillText("แผนที่เซลล์", x + 36, y + 48);
  g.font = '600 26px "Roboto Mono"';
  g.fillText("1 ช่อง 40 m", x + 36, y + 92);
  g.lineWidth = 10;
  g.strokeStyle = "#5a3a1c";
  g.strokeRect(x + 5, y + 5, w - 10, h - 10);
  g.restore();
}

function plate(g: CanvasRenderingContext2D, p: Plate, x: number, y: number, w: number, h: number): void {
  const shade = g.createLinearGradient(0, y, 0, y + h);
  shade.addColorStop(0, "#e7c67c");
  shade.addColorStop(0.5, "#cfa553");
  shade.addColorStop(1, "#b98d3d");
  g.fillStyle = shade;
  g.fillRect(x, y, w, h);
  g.strokeStyle = "#7a5a22";
  g.lineWidth = 4;
  g.strokeRect(x + 6, y + 6, w - 12, h - 12);
  g.fillStyle = "#2a1d0c";
  g.textAlign = "center";
  g.textBaseline = "alphabetic";
  g.fillText(p.text, x + w / 2, y + 66);
}
