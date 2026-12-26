import {
  BufferAttribute,
  Group,
  type Material,
  Mesh,
  type Object3D,
  PointLight,
  Quaternion,
  SpotLight,
  Vector3,
  Vector4,
} from "three";
import type { Sight } from "../cell/atlas.ts";
import { hull, night } from "../cell/material.ts";
import type { Skin } from "../cell/skin.ts";
import type { Control, Gauge, Readings, Settings } from "./controls.ts";
import { drawFaces, needle } from "./faces.ts";
import { Glass } from "./glass.ts";
import { cutPorts, lightShip, shipMaterial } from "./material.ts";
import type { Fixture, Move, ShipPlan } from "./plan.ts";
import { Sonar } from "./sonar.ts";

/** ของที่ขยับหรือกดได้ `inner` คือส่วนที่ขยับ */
export interface Part {
  fixture: Fixture;
  mount: Group;
  inner: Group;
  /** จุดกลางกับรัศมีของชิ้น ในพิกัดของ `inner` */
  heart: Vector3;
  reach: number;
}

/** ค่าที่ไม่ได้มาจากระบบใน Rust */
export interface Extras {
  /** พวงมาลัย ลบหนึ่งถึงหนึ่ง บวกคือหันซ้าย */
  helm: number;
  pitch: number;
  screw: number;
  /** ค่าของคันเร่งที่คนขับสั่งอยู่จริง รวมปุ่มบนแป้น */
  thrust: number;
  suit: number;
}

const ORIGIN = new Vector3();
/** ช่องกระจกบนบานประตู */
const WINDOWS: Record<string, { hole: Vector4; axis: Vector3 }> = {
  DoorLeaf: { hole: new Vector4(0, 0, -0.42, 0.118), axis: new Vector3(0, 1, 0) },
  OuterDoorLeaf: { hole: new Vector4(-0.4, 0.38, 0, 0.122), axis: new Vector3(0, 0, 1) },
};

/** ยานทั้งลำ ทุกชิ้นขยับตามระบบจริง */
export class ShipModel {
  readonly root = new Group();
  readonly tilt = new Group();
  readonly parts: Part[] = [];
  readonly sonar: Sonar;
  private readonly glass = new Glass();
  private readonly panes: Mesh[] = [];
  private readonly lit = new Map<Control, { value: number }>();
  private readonly glow = new Map<Control, { value: number }>();
  private readonly backlight = { value: 0 };
  private readonly screen = { value: 0 };
  private readonly solid: Material = shipMaterial();
  private readonly lamp = new SpotLight("#fff0cf", 160, 70, 0.6, 0.7, 1.25);
  /** แสงห้องที่ลอดกระจกออกไปโดนของข้างนอก */
  private readonly spill = new PointLight("#ffb765", 0, 7, 1.4);

  private constructor(
    private readonly plan: ShipPlan,
    private readonly skins: ReadonlyMap<string, Skin>,
    sights: readonly Sight[],
  ) {
    this.sonar = new Sonar(sights);
    cutPorts(plan.ports);
    this.root.rotation.order = "YZX";
    this.root.add(this.tilt);
    const chains = new Map<string, Group>();
    for (const f of plan.fixtures) this.fix(f, chains);
    this.lamp.position.set(4.9, 0.6, 0);
    this.lamp.target.position.set(14, -0.6, 0);
    this.spill.position.set(1.2, 0.5, 0);
    this.tilt.add(this.lamp, this.lamp.target, this.spill);
  }

  static async create(plan: ShipPlan, skins: ReadonlyMap<string, Skin>, sights: readonly Sight[]): Promise<ShipModel> {
    const ship = new ShipModel(plan, skins, sights);
    const { map, dials, plates } = await drawFaces(plan, sights);
    ship.tilt.add(
      new Mesh(dials, shipMaterial({ glow: ship.backlight }, false, map)),
      new Mesh(plates, shipMaterial({}, false, map)),
    );
    return ship;
  }

  /** ผิวที่เรืองตามช่องควบคุม ช่องละหนึ่งชุด */
  private material(f: Fixture): Material {
    const window = WINDOWS[f.kind];
    if (window) return shipMaterial(window);
    if (!f.lit) return this.solid;
    const pool = f.control ? this.glow : this.lit;
    let v = pool.get(f.lit);
    if (!v) pool.set(f.lit, (v = { value: 0 }));
    return shipMaterial(f.control ? { glow: v } : { lit: v });
  }

  private fix(f: Fixture, chains: Map<string, Group>): void {
    const [mount, inner] = [new Group(), new Group()];
    mount.position.fromArray(f.at);
    mount.quaternion.copy(new Quaternion(...f.turn));
    mount.scale.setScalar(f.scale ?? 1);
    mount.add(inner);
    const before = f.chain && f.link ? chains.get(`${f.chain}${f.link - 1}`) : undefined;
    if (before) {
      const last = this.plan.fixtures.find((x) => x.chain === f.chain && x.link === f.link! - 1);
      mount.position.set(last?.length ?? 1, 0, 0);
    }
    (before ?? this.tilt).add(mount);
    if (f.chain) chains.set(`${f.chain}${f.link}`, inner);
    if (f.sonar) {
      this.screenFace(inner, f.sonar);
      return;
    }
    const skin = this.skins.get(f.kind);
    if (!skin) throw new Error(`ไม่มีโมเดล ${f.kind}`);
    if (skin.solid) inner.add(new Mesh(skin.solid, this.material(f)));
    if (skin.film) {
      const water = f.water !== undefined;
      const pane = new Mesh(skin.film, water ? shipMaterial({}, true) : this.glass.material);
      pane.renderOrder = water ? 1 : 2;
      if (!water) this.panes.push(pane);
      inner.add(pane);
    }
    const shape = skin.solid ?? skin.film!;
    shape.computeBoundingSphere();
    const { center, radius } = shape.boundingSphere!;
    this.parts.push({ fixture: f, mount, inner, heart: center.clone(), reach: radius * (f.scale ?? 1) });
  }

  private screenFace(into: Group, r: number): void {
    const skin = this.skins.get("SonarCase");
    if (!skin) return;
    // วงกลมหันตามแกน y ของชิ้น ขอบบนคือลบ z
    const n = 48;
    const [p, t, c, s, k] = [[] as number[], [] as number[], [] as number[], [] as number[], [] as number[]];
    for (let i = 0; i < n; i++)
      for (const a of [null, (i / n) * Math.PI * 2, ((i + 1) / n) * Math.PI * 2]) {
        const [x, y] = a === null ? [0, 0] : [Math.cos(a), Math.sin(a)];
        p.push(x * r, 0.004, -y * r);
        k.push(0, 1, 0);
        t.push((x + 1) / 2, (y + 1) / 2);
        c.push(1, 1, 1, 1);
        s.push(0.2, 0, 0, 0);
      }
    const g = skin.solid!.clone();
    for (const name of Object.keys(g.attributes)) g.deleteAttribute(name);
    g.setIndex(null);
    for (const [name, list, size] of [
      ["position", p, 3],
      ["normal", k, 3],
      ["uv", t, 2],
      ["color", c, 4],
      ["surf", s, 4],
    ] as const)
      g.setAttribute(name, new BufferAttribute(new Float32Array(list), size));
    g.computeBoundingSphere();
    into.add(new Mesh(g, shipMaterial({ glow: this.screen }, false, this.sonar.map)));
  }

  /** วางยานตามผลจากสมอง */
  pose(s: Float32Array): void {
    this.root.position.set(s[0]!, s[1]!, s[2]!);
    this.root.rotation.set(0, s[3]!, s[4]!);
    this.tilt.rotation.x = s[5]!;
    this.root.updateMatrixWorld();
  }

  /** ขยับทุกชิ้นและปรับไฟตามระบบ */
  update(dt: number, r: Readings, set: Settings, powered: boolean, x: Extras): void {
    const on = (c: Control): number => (powered ? set[c] : 0);
    for (const [c, v] of this.lit) v.value = c === "Engine" ? (r.rpm > 60 ? 1 : 0) : on(c) ? 1 : 0.02;
    for (const [c, v] of this.glow) v.value = set[c] > 0.5 ? 0.3 - 0.16 * night.value : 0;
    this.backlight.value = powered ? 0.035 * night.value : 0;
    this.screen.value = on("Sonar") ? 0.5 - 0.32 * night.value : 0;
    this.lamp.visible = on("HeadLamp") > 0.5;
    this.lamp.intensity = 160 - 128 * night.value;
    this.spill.intensity = 2.4 * night.value * on("CabinLight");
    for (const p of this.parts) this.animate(p, r, set, x);
    lightShip(this.tilt.matrixWorld, on);
    hull.value.copy(this.tilt.matrixWorld).invert();
    const { x: px, y: py, z: pz } = this.root.position;
    this.sonar.draw(dt, on("Sonar") > 0.5, px, py, pz, this.root.rotation.y);
  }

  private value(m: Move, r: Readings, set: Settings, x: Extras): number {
    const [from, name] = m.by.split(":") as [string, string | undefined];
    if (from === "helm") return (x.helm + 1) / 2;
    if (from === "pitch") return (x.pitch + 1) / 2;
    if (from === "gauge") {
      const v = r[name as Gauge];
      return name!.startsWith("fuel") ? v / 100 : v;
    }
    if (name === "Throttle") return (x.thrust + 1) / 2;
    const v = set[name as Control];
    return name === "SideFan" || name === "Ballast" || name === "Trim" ? (v + 1) / 2 : v;
  }

  private animate(p: Part, r: Readings, set: Settings, x: Extras): void {
    const { fixture: f, inner } = p;
    if (f.dial !== undefined) {
      const d = this.plan.dials[f.dial]!;
      const goal = needle(d, r[d.gauge]);
      // เข็มมีน้ำหนัก ไหลเข้าหาค่า เข็มทิศข้ามศูนย์ทางสั้น
      let gap = goal - inner.rotation.y;
      if (d.gauge === "heading") gap = Math.atan2(Math.sin(gap), Math.cos(gap));
      inner.rotation.y += gap * 0.2;
    } else if (f.spin) inner.rotation.y = x.screw * f.spin;
    else if (f.crank) inner.rotation.y = r.crank * f.crank;
    else if (f.rock) inner.rotation.z = r.rpm > 1 ? f.rock[0] * Math.sin(r.crank + f.rock[1]) : 0;
    else if (f.water) this.flood(p, f.water, r.lock_water / 100);
    else if (f.suit !== undefined) p.mount.visible = x.suit !== f.suit;
    else if (f.move) shift(inner, f.move, this.value(f.move, r, set, x));
  }

  private flood({ mount, inner }: Part, [length, floor, wall]: [number, number, number], level: number): void {
    mount.visible = level > 0.004;
    const y = level * 1.95;
    inner.position.y = y;
    inner.scale.set(length, 1, 2 * Math.sqrt(Math.max(0.01, wall ** 2 - (floor + y) ** 2)) * 0.99);
  }

  /** ถ่ายภาพสะท้อนลงกระจก */
  reflect(renderer: Parameters<Glass["look"]>[0], scene: Parameters<Glass["look"]>[1], inside: boolean): void {
    const at = this.tilt.localToWorld(ORIGIN.clone().set(inside ? 1.9 : 1.6, inside ? 0.35 : 0.6, 0));
    this.glass.look(renderer, scene, at, inside, inside ? this.panes : [this.root]);
  }

  /** จำนวนชิ้นที่กดหรือโยกได้ */
  get touchable(): Part[] {
    return this.parts.filter(
      (p) => p.fixture.control || p.fixture.helm || p.fixture.seat !== undefined || p.fixture.suit !== undefined,
    );
  }

  dispose(): void {
    this.glass.dispose();
  }
}

/** ขยับชิ้นตามแกนของตัวปั้น แกน z ของตัวปั้นคือแกน y ของเว็บ */
function shift(o: Object3D, m: Move, t: number): void {
  const v = m.from + (m.to - m.from) * t;
  if (m.how === "stretch") o.scale.x = Math.max(0.001, v);
  else if (m.how === "slide") {
    if (m.axis === "x") o.position.x = v;
    else if (m.axis === "z") o.position.y = v;
    else o.position.z = -v;
  } else if (m.axis === "x") o.rotation.x = v;
  else if (m.axis === "z") o.rotation.y = v;
  else o.rotation.z = -v;
}
