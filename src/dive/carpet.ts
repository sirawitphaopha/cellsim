import { Group, type InstancedMesh, Quaternion, Vector3 } from "three";
import { detail, filmMaterial, solidMaterial } from "../cell/material.ts";
import { type Gate, STRIDE, stamp, type Swarm } from "../cell/swarm.ts";
import { Bilayer } from "../wasm/pkg/cell_wasm.js";

export interface SkinWorld {
  spacing: number;
  scale: number;
  girth: number;
  holes: number[];
  proteins: { kind: string; share: number }[];
}

/** ไขมันปูจริงในระยะนี้ ไกลกว่านี้เป็นลายลูกแก้วบนผืน */
export const CARPET = 9;
const CLOSE = 2.2;
const FINE: Gate = [0, CLOSE];
const ROUGH: Gate = [CLOSE, CARPET];

interface Tile {
  shown: InstancedMesh[];
  /** ไขมันตัวละเอียด มีเมื่อยานเข้าใกล้แผ่นนี้ */
  fine: InstancedMesh[] | null;
  fat: number[];
  middle: Vector3;
}

/** ของที่ลอดรูโปรตีนแต่ละชนิด ทิศบวกคือออกนอกเซลล์ */
const CARGO: Record<string, readonly (readonly [kind: string, way: 1 | -1, speed: number])[]> = {
  Glut: [["Glucose", -1, 0.35]],
  Aquaporin: [["Water", -1, 0.6]],
  IonChannel: [["Potassium", 1, 0.7]],
  SodiumPump: [
    ["Sodium", 1, 0.3],
    ["Potassium", -1, 0.22],
  ],
};
/** ระยะที่ของวิ่งผ่านเยื่อ เมตร */
const TRIP = 2.4;

const UP = new Vector3(0, 1, 0);

/** เยื่อหุ้มเซลล์รอบยาน ไขมันสองชั้นมีขาจริง โปรตีนฝังอยู่ และสารอาหารลอดรู */
export class Carpet {
  readonly root = new Group();
  private readonly tiles = new Map<string, Tile>();
  private readonly source: Bilayer;
  private readonly soft = [solidMaterial("carpet"), filmMaterial("carpet")] as const;

  constructor(
    private readonly swarm: Swarm,
    private readonly wall: number,
    private readonly skin: SkinWorld,
  ) {
    this.source = new Bilayer(
      wall,
      skin.spacing,
      skin.girth,
      Float32Array.from(skin.holes),
      Float32Array.from(skin.proteins, (p) => p.share),
    );
  }

  get load(): { tiles: number } {
    return { tiles: this.tiles.size };
  }

  private make(row: number, col: number): Tile {
    const seats = this.source.tile(row, col);
    const fat: number[] = [];
    const guests = new Map<string, number[]>();
    const out = new Vector3();
    const [stand, spin, way] = [new Quaternion(), new Quaternion(), new Quaternion()];
    const flip = new Quaternion().setFromAxisAngle(new Vector3(1, 0, 0), Math.PI);
    const { scale } = this.skin;
    const put = (list: number[], r: number, q: Quaternion, speed = 0, trip = 0, k = scale): void => {
      list.push(out.x * r, out.y * r, out.z * r, q.x, q.y, q.z, q.w, k, k, 0, speed, trip);
    };
    const book = (name: string): number[] => {
      const list = guests.get(name) ?? [];
      guests.set(name, list);
      return list;
    };
    for (let i = 0; i < seats.length; i += 5) {
      out.fromArray(seats, i);
      stand.setFromUnitVectors(UP, out).multiply(spin.setFromAxisAngle(UP, seats[i + 3]!));
      const kind = seats[i + 4]!;
      if (kind < 0) {
        put(fat, this.wall, stand);
        continue;
      }
      const name = this.skin.proteins[kind]!.kind;
      put(book(name), this.wall, stand);
      for (const [cargo, dir, speed] of CARGO[name] ?? []) {
        way.copy(stand);
        if (dir < 0) way.multiply(flip);
        // สามตัวเว้นระยะเท่ากันบนสายพานเดียว
        for (let n = 0; n < 3; n++)
          put(book(cargo), this.wall - dir * (TRIP / 2 - (n * TRIP) / 3), way, speed, TRIP / 3);
      }
    }
    const made = this.stamp("LipidPairLow", fat, ROUGH, this.soft);
    for (const [name, list] of guests) made.push(...this.stamp(name, list, [0, -14], this.swarm.materials));
    const half = Math.floor(seats.length / 10) * 5;
    return { shown: made, fine: null, fat, middle: new Vector3().fromArray(seats, half).multiplyScalar(this.wall) };
  }

  private stamp(name: string, list: number[], gate: Gate, materials: Swarm["materials"]): InstancedMesh[] {
    const rows = Array.from({ length: list.length / STRIDE }, (_, i) => i * STRIDE);
    return rows.length ? stamp(name, this.swarm.skin(name), list, rows, gate, materials) : [];
  }

  look(from: Vector3, budget = 3): void {
    const want = this.source.near(from.x, from.y, from.z, CARPET * detail.value);
    const keep = new Set<string>();
    let left = budget;
    for (let i = 0; i < want.length; i += 2) {
      const key = `${want[i]},${want[i + 1]}`;
      keep.add(key);
      if (this.tiles.has(key) || !left) continue;
      left--;
      const made = this.make(want[i]!, want[i + 1]!);
      this.tiles.set(key, made);
      if (made.shown.length) this.root.add(...made.shown);
    }
    for (const t of this.tiles.values()) {
      if (t.fine || t.middle.distanceTo(from) > CLOSE + 1.8) continue;
      t.fine = this.stamp("LipidPair", t.fat, FINE, this.soft);
      if (t.fine.length) this.root.add(...t.fine);
    }
    if (this.tiles.size <= keep.size + 14) return;
    for (const [key, made] of this.tiles) {
      if (keep.has(key)) continue;
      const gone = [...made.shown, ...(made.fine ?? [])];
      this.root.remove(...gone);
      for (const m of gone) m.dispose();
      this.tiles.delete(key);
    }
  }

  dispose(): void {
    this.source.free();
  }
}
