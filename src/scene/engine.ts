import { Vector3 } from "three";
import { type Ligand, LIGANDS } from "../game/catalog.ts";
import { discover, getState, setState } from "../game/store.ts";
import { Energy } from "../wasm/pkg/cell_wasm.js";
import { loadAssets } from "./assets.ts";
import { CameraRig, type Orbit } from "./camera.ts";
import { World, clock } from "./environment.ts";
import { Controls } from "./controls.ts";
import { Hands } from "./hands.ts";
import { Interior } from "./interior.ts";
import { Journey, gatePose } from "./journey.ts";
import { GATE, MembraneView, RADIUS } from "./membrane.ts";
import { MitoView } from "./mito.ts";
import { Receptors } from "./receptors.ts";
import { KIND, Sea } from "./sea.ts";

const OUTER: Orbit = {
  center: new Vector3(),
  near: 11.9,
  far: 48,
  low: 0.12,
  high: 3.0,
  skim: RADIUS,
  cage: 0,
  floor: 11.4,
  roam: 14,
};
const HOME = { theta: 0.05, phi: 1.32, dist: 34 };
const GATE_VIEW = { theta: Math.atan2(GATE.x, GATE.z), phi: Math.acos(GATE.y) };

/** ฉากทั้งหมด เริ่มครั้งเดียวต่อหน้า หน้าจอสั่งงานผ่านเมธอดของตัวนี้ */
export class Engine {
  private readonly rig = new CameraRig(OUTER);
  private readonly hands: Hands;
  private last = 0;
  private slow = 0;
  private frames = 0;
  private stopped = false;

  static async create(canvas: HTMLCanvasElement): Promise<Engine> {
    const world = new World(canvas);
    const assets = await loadAssets();
    const membrane = new MembraneView(assets);
    const receptors = new Receptors(assets, membrane);
    const sea = new Sea(assets, receptors.ports({ channel: KIND.sodium, glut: KIND.glucose }));
    const mito = new MitoView(assets);
    const interior = new Interior(assets, mito.core, mito.radius);
    return new Engine(canvas, world, membrane, receptors, sea, mito, interior, assets);
  }

  private readonly journey: Journey;
  private readonly controls: Controls;

  private constructor(
    private readonly canvas: HTMLCanvasElement,
    private readonly world: World,
    private readonly membrane: MembraneView,
    private readonly receptors: Receptors,
    private readonly sea: Sea,
    readonly mito: MitoView,
    private readonly interior: Interior,
    assets: Awaited<ReturnType<typeof loadAssets>>,
  ) {
    this.journey = new Journey(assets, membrane, receptors, this.rig, {
      enter: () => this.showInside(true),
      done: () => this.arrive(),
    });
    this.hands = new Hands(canvas, this.rig, receptors, sea, mito, interior);
    world.scene.add(
      membrane.group,
      receptors.group,
      sea.group,
      mito.group,
      interior.group,
      this.journey.group,
      this.hands.ring,
    );
    this.showInside(false);
    this.rig.aim(HOME.theta, HOME.phi, HOME.dist, true);
    this.controls = new Controls(canvas, {
      grab: (x, y) => this.hands.grab(x, y),
      carry: (x, y) => this.hands.carry(x, y),
      drop: () => this.hands.drop(),
      turn: (dx, dy) => this.free() && this.rig.drag(dx, dy),
      slide: (dx, dy) => this.free() && this.rig.slide(dx, dy),
      zoom: (k) => this.zoomBy(k),
      hover: (x, y) => this.hands.hover(x, y),
      tap: (x, y) => this.hands.tap(x, y),
    });
    new ResizeObserver(() => this.resize()).observe(canvas);
    this.resize();
    // แถบระยะเริ่มตรงกับที่กล้องอยู่จริง
    setState({ phase: "outside", zoom: this.rig.zoom });
    requestAnimationFrame((t) => {
      this.last = t;
      this.frame(t);
    });
  }

  dispose(): void {
    this.stopped = true;
    this.controls.dispose();
  }

  private resize(): void {
    const { clientWidth: w, clientHeight: h } = this.canvas;
    if (!w || !h) return;
    this.world.resize(w, h);
    this.rig.resize(w, h);
  }

  private free(): boolean {
    const p = getState().phase;
    return p === "outside" || p === "inside";
  }

  private showInside(inside: boolean): void {
    this.membrane.setInside(inside);
    this.sea.group.visible = !inside;
    this.interior.group.visible = this.mito.group.visible = inside;
    this.world.setMood(inside);
    this.hands.mark(null);
  }

  /** เลื่อนเข้าออก ค่าบวกคือเข้าใกล้ สุดระยะแล้วเข้าต่อคือไปที่ประตู ออกต่อจากข้างในคือออกนอกเซลล์ */
  zoomBy(k: number): void {
    const { phase } = getState();
    if (phase === "gate") {
      if (k < 0) this.leaveGate();
      return;
    }
    if (!this.free()) return;
    const before = this.rig.zoom;
    if (phase === "outside" && before >= 0.999 && k > 0) return this.goGate();
    if (phase === "inside" && before <= 0.001 && k < 0) return this.goOut();
    this.rig.zoom = before + k;
    setState({ zoom: Math.min(1, Math.max(0, this.rig.zoom)) });
  }

  goGate(): void {
    if (getState().phase !== "outside") return;
    this.hands.mark(null);
    this.rig.aim(GATE_VIEW.theta, GATE_VIEW.phi, 14);
    this.rig.recentre();
    this.rig.pin(gatePose());
    this.rig.glide(1.8);
    setState({ phase: "gate", wrong: null, selected: null, album: false, zoom: 1, hover: "", notice: "" });
  }

  leaveGate(): void {
    if (getState().phase !== "gate") return;
    this.rig.pin(null);
    this.rig.zoom = 0.55;
    this.rig.glide(1.4);
    setState({ phase: "outside", wrong: null, zoom: 0.55 });
  }

  /** เลือกโมเลกุลที่ประตู คืนค่าว่าเข้าคู่กับตัวรับไหม */
  choose(id: Ligand): void {
    if (getState().phase !== "gate") return;
    if (id !== "ldl") {
      setState({ wrong: LIGANDS.some((l) => l.id === id) ? id : null });
      return;
    }
    discover("ldlr", false);
    setState({ phase: "journey", wrong: null, caption: "" });
    this.journey.start();
  }

  skip(): void {
    this.journey.skip();
  }

  private arrive(): void {
    const c = this.mito.core.a.clone().add(this.mito.core.b).multiplyScalar(0.5);
    this.rig.orbit = { center: c, near: 2.4, far: 11, low: 0.15, high: 2.7, skim: 0, cage: 7.1, floor: 0, roam: 4.5 };
    this.rig.pin(null);
    this.rig.aim(0.3, 1.02, 7.4, true);
    this.rig.glide(2);
    setState({ phase: "inside", caption: "", zoom: this.rig.zoom, selected: null });
  }

  goOut(): void {
    if (getState().phase !== "inside") return;
    if (this.mito.isOpen) setState({ roofOpen: this.mito.toggle() });
    this.showInside(false);
    this.rig.orbit = OUTER;
    this.rig.aim(GATE_VIEW.theta, GATE_VIEW.phi, 13, true);
    this.rig.glide(0.01);
    this.rig.update(0.02);
    this.rig.aim(HOME.theta, HOME.phi, HOME.dist);
    this.receptors.cull(this.rig.camera.position);
    setState({ phase: "outside", selected: null, hover: "", zoom: this.rig.zoom });
  }

  toggleRoof(): void {
    if (getState().phase !== "inside") return;
    const open = this.mito.toggle();
    if (open) {
      this.rig.aim(0.3, 0.62, 5.6);
      this.rig.glide(1.6);
    }
    discover("mito", false);
    setState({ roofOpen: open, zoom: this.rig.zoom });
  }

  feed(what: "oxygen" | "fuel"): void {
    if (this.mito.isOpen) this.mito.feed(what);
  }

  /** กลับไปมุมมองแรกของที่ที่ยืนอยู่ */
  home(): void {
    const { phase } = getState();
    if (phase === "outside") this.rig.aim(HOME.theta, HOME.phi, HOME.dist);
    else if (phase === "inside") this.rig.aim(0.3, 1.02, 7.4);
    else return;
    this.rig.recentre();
    this.rig.glide(1);
    setState({ zoom: this.rig.zoom });
  }

  private frame(now: number): void {
    if (this.stopped) return;
    requestAnimationFrame((t) => this.frame(t));
    const dt = Math.min(0.1, Math.max(0, (now - this.last) / 1000));
    this.last = now;
    this.tick(dt);
  }

  /** เดินหนึ่งเฟรม */
  tick(dt: number): void {
    clock.value += dt;
    this.watchSpeed(dt);
    this.journey.update(dt);
    this.rig.update(dt);
    const inside = this.mito.group.visible;
    if (inside) {
      this.interior.update(dt, this.rig.camera.position);
      if (this.frames++ % 8 === 0) {
        this.receptors.cullInside(this.rig.camera.position, this.rig.camera.getWorldDirection(new Vector3()));
      }
      this.mito.update(dt);
      const [oxygen, fuel, gradient, atp] = this.mito.energy.state();
      // ปัดเลขก่อนส่ง หน้าจอจึงวาดใหม่เฉพาะตอนแถบขยับให้เห็น
      const round = (v: number): number => Math.round(v * 100) / 100;
      setState({ oxygen: round(oxygen!), fuel: round(fuel!), gradient: round(gradient!), atp: atp! });
      if (atp! >= Energy.goal() && !getState().found.includes("synthase")) discover("synthase", false);
    } else {
      this.sea.update(dt, this.receptors.portsNow(), this.rig.camera.position);
      this.hands.tell(dt);
      this.receptors.cull(this.rig.camera.position);
      this.hands.follow(dt);
      // ตัวรับไหลช้า วาดเงาใหม่ทุกหกเฟรมก็พอ
      if (this.frames++ % 6 === 0) this.world.shadows();
    }
    this.membrane.cull(this.rig.camera.position);
    this.world.mist(inside ? 14 : this.rig.camera.position.length());
    if (this.journey.running) this.world.shadows();
    this.world.renderer.render(this.world.scene, this.rig.camera);
  }

  private watchSpeed(dt: number): void {
    if (document.hidden) return;
    this.slow = dt > 0.026 ? this.slow + dt : Math.max(0, this.slow - dt * 2);
    if (this.slow > 1.5) {
      this.slow = 0;
      if (this.world.relax()) this.resize();
    }
  }
}
