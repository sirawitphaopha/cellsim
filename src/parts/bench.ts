import { Vector3 } from "three";
import { type Atlas, loadAtlas, loadNames, type Names } from "../cell/atlas.ts";
import { powerOf } from "../cell/energy.ts";
import { power } from "../cell/material.ts";
import { loadSkin, type Skin } from "../cell/skin.ts";
import { loadPlan } from "../ship/plan.ts";
import { Assembly, gather, ship } from "./assembly.ts";
import type { Entry } from "./catalog.ts";
import { Piece } from "./piece.ts";
import { View } from "./view.ts";

/** สิ่งที่เลือกอยู่ */
export type Choice =
  | { type: "part"; index: number; name: string; material: string; kin: number }
  | { type: "machine"; kind: string; number: number };

export interface Opened {
  entry: Entry;
  /** จำนวนชิ้นที่ถอดได้ในหน้านี้ */
  count: number;
  /** ขนาดกว้าง สูง ลึก หน่วยที่ปั้น */
  size: [number, number, number];
  /** ขนาดจากป้ายในโลกขับยาน มีเฉพาะออร์แกเนลล์ทั้งตัว */
  label: string;
  /** ชนิดเครื่องที่ประกอบอยู่ มีเฉพาะออร์แกเนลล์ทั้งตัว */
  kinds: { kind: string; count: number; hidden: boolean }[];
  /** ชิ้นส่วนแยกตามชื่อ มีเฉพาะชิ้นเดี่ยว */
  groups: { name: string; material: string; first: number; count: number }[];
}

/** รวมชิ้นที่ชื่อและวัสดุเดียวกัน */
function groupsOf(names: Names[string]): Opened["groups"] {
  const seen = new Map<number, { first: number; count: number }>();
  names.index.forEach((w, i) => {
    const g = seen.get(w);
    if (g) g.count++;
    else seen.set(w, { first: i, count: 1 });
  });
  return [...seen].map(([w, g]) => ({ name: names.words[w]![0], material: names.words[w]![1], ...g }));
}

/** โต๊ะแยกชิ้น เปิดทีละหน้า */
export class Bench {
  readonly view: View;
  private readonly skins = new Map<string, Skin>();
  private piece: Piece | null = null;
  private assembly: Assembly | null = null;
  private atlas: { atlas: Atlas; places: Float32Array } | null = null;
  private names: Names | null = null;
  private ticket = 0;
  private picked: number[] = [];
  private readonly off = new AbortController();
  onChoose: (c: Choice | null) => void = () => undefined;

  constructor(private readonly canvas: HTMLCanvasElement) {
    this.view = new View(canvas);
    this.view.before = () => this.assembly?.look(this.view.camera.position);
    this.listen();
  }

  private async skin(kind: string): Promise<Skin> {
    const have = this.skins.get(kind);
    if (have) return have;
    const s = await loadSkin(kind);
    this.skins.set(kind, s);
    return s;
  }

  /** เปิดหน้าของชิ้นหนึ่ง คืน `null` ถ้าระหว่างโหลดเปลี่ยนไปเปิดหน้าอื่นแล้ว */
  async open(entry: Entry): Promise<Opened | null> {
    const mine = ++this.ticket;
    if (!this.names || !this.atlas) {
      const [names, atlas] = await Promise.all([loadNames(), loadAtlas()]);
      [this.names, this.atlas] = [names, atlas];
    }
    const opened = entry.scope ? await this.openAssembly(entry, mine) : await this.openPiece(entry, mine);
    return mine === this.ticket ? opened : null;
  }

  private clear(): void {
    if (this.piece) this.view.scene.remove(this.piece.root);
    if (this.assembly) this.view.scene.remove(this.assembly.swarm.root);
    this.piece?.dispose();
    this.assembly?.dispose();
    [this.piece, this.assembly, this.picked] = [null, null, []];
    this.onChoose(null);
  }

  private async openPiece(entry: Entry, mine: number): Promise<Opened | null> {
    const names = this.names?.[entry.id];
    if (!names) throw new Error(`ไม่มีรายชื่อชิ้นส่วนของ ${entry.id}`);
    const skin = await this.skin(entry.id);
    if (mine !== this.ticket) return null;
    this.clear();
    const e = powerOf(entry.id);
    power.value.set(e?.level ?? 0, e?.hue ?? 0);
    const piece = new Piece(skin, names);
    this.piece = piece;
    this.view.scene.add(piece.root);
    this.view.frame(new Vector3(), 1);
    const box = piece.size;
    return { entry, count: piece.count, size: [box.x, box.y, box.z], label: "", kinds: [], groups: groupsOf(names) };
  }

  private async openAssembly(entry: Entry, mine: number): Promise<Opened | null> {
    const { atlas, places } = this.atlas!;
    const rows = entry.scope === "ship" ? ship(await loadPlan()) : gather(entry, atlas, places);
    const need = new Set<string>();
    for (const kind of rows.keys()) {
      need.add(kind);
      const low = atlas.kinds[kind]?.low;
      if (low) need.add(low);
    }
    await Promise.all([...need].map((k) => this.skin(k)));
    if (mine !== this.ticket) return null;
    this.clear();
    const made = new Assembly(atlas, this.skins, rows, entry.id);
    this.assembly = made;
    this.view.scene.add(made.swarm.root);
    const sight = atlas.sights.find((s) => s.id === entry.id);
    const face = sight?.view;
    this.view.frame(made.middle, made.reach, face && entry.id !== "mito" ? new Vector3(...face) : undefined);
    return {
      entry,
      count: made.kinds.reduce((n, k) => n + k.count * (this.names?.[k.kind]?.index.length ?? 1), 0),
      size: [1, 1, 1],
      label:
        sight?.size ??
        (entry.id === "ship"
          ? "ยาว 11.5 m กว้าง 5 m ขนาดคนจริง"
          : `กระจายทั่วเซลล์กว้าง ${Math.round(made.reach * 1.155)} m`),
      kinds: made.kinds.filter((k) => !/(Low|Mid)$/.test(k.kind)),
      groups: [],
    };
  }

  /** กดคือเลือก กดค้างบนชิ้นที่เลือกแล้วลากคือดึงออก ลากที่อื่นคือหมุน */
  private listen(): void {
    const { signal } = this.off;
    let down: { x: number; y: number; grab: boolean } | null = null;
    let moved = 0;
    this.canvas.addEventListener(
      "pointerdown",
      (e) => {
        if (e.button !== 0) return;
        moved = 0;
        const i = this.picked.length ? (this.piece?.pick(this.view, e.clientX, e.clientY) ?? -1) : -1;
        const grab = this.picked.includes(i);
        down = { x: e.clientX, y: e.clientY, grab };
        this.view.orbit.enabled = !grab;
        if (grab) this.canvas.setPointerCapture(e.pointerId);
      },
      { signal, capture: true },
    );
    this.canvas.addEventListener(
      "pointermove",
      (e) => {
        if (!down) return;
        const [dx, dy] = [e.clientX - down.x, e.clientY - down.y];
        moved += Math.abs(dx) + Math.abs(dy);
        [down.x, down.y] = [e.clientX, e.clientY];
        if (!down.grab || !this.piece) return;
        this.piece.drag(this.picked, this.view.pull(dx, dy, this.piece.where(this.picked[0]!)));
      },
      { signal },
    );
    const release = (e: PointerEvent): void => {
      if (!down) return;
      down = null;
      this.view.orbit.enabled = true;
      if (moved < 6 && e.type === "pointerup") this.tap(e.clientX, e.clientY);
    };
    this.canvas.addEventListener("pointerup", release, { signal });
    this.canvas.addEventListener("pointercancel", release, { signal });
  }

  private tap(x: number, y: number): void {
    if (this.piece) {
      const i = this.piece.pick(this.view, x, y);
      if (i === null) this.choose([]);
      else this.choose([i]);
    } else if (this.assembly) {
      const p = this.assembly.pick(this.view, x, y);
      this.onChoose(p && { type: "machine", ...p });
    }
  }

  /** เลือกชิ้นตามเลขที่ ว่างคือเลิกเลือก */
  choose(list: number[]): void {
    const { piece } = this;
    if (!piece) return;
    this.picked = list;
    piece.select(list);
    const i = list[0];
    if (i === undefined) return this.onChoose(null);
    const [name, material] = piece.names.words[piece.names.index[i]!]!;
    this.onChoose({ type: "part", index: i, name, material, kin: piece.kin(i).length });
  }

  /** เลือกทุกชิ้นที่เหมือนชิ้นนี้ */
  chooseKin(i: number): void {
    if (this.piece) this.choose(this.piece.kin(i));
  }

  part(amount: number): void {
    this.piece?.part(amount);
    this.assembly?.part(amount);
  }

  hide(): void {
    this.piece?.hide(this.picked);
    this.picked = [];
    this.onChoose(null);
  }

  only(): void {
    this.piece?.only(this.picked);
  }

  /** ซ่อนชนิดเครื่องของออร์แกเนลล์ คืนรายการล่าสุด */
  hideKinds(hidden: string[]): Opened["kinds"] {
    if (!this.assembly) return [];
    this.assembly.choose(null);
    this.onChoose(null);
    this.assembly.show(this.view, hidden);
    return this.assembly.kinds.filter((k) => !/(Low|Mid)$/.test(k.kind));
  }

  restore(): void {
    this.piece?.restore();
    this.picked = [];
    this.onChoose(null);
  }

  get seen(): number {
    return this.piece?.seen ?? 0;
  }

  dispose(): void {
    this.ticket++;
    this.clear();
    this.off.abort();
    this.view.dispose();
  }
}
