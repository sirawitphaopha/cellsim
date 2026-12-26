import { PerspectiveCamera, Vector3 } from "three";
import { detail, time, vessel } from "../cell/material.ts";
import { Submarine } from "../wasm/pkg/cell_wasm.js";
import { describe, type Stop, stopsOf } from "./guide.ts";
import { Captain } from "../ship/captain.ts";
import { Eye, Pace } from "./eye.ts";
import { reins } from "./reins.ts";
import { getHud, setHud } from "./hud.ts";
import { HelmInput, type Orders } from "./helm.ts";
import { type Loaded, loadWorld } from "./load.ts";

const REST: Orders = { thrust: 0, strafe: 0, lift: 0, yaw: 0, pitch: 0, boost: false };

export class DiveGame {
  readonly input: HelmInput;
  readonly stops: Stop[];
  private sub: Submarine;
  private readonly watch: ResizeObserver;
  readonly eye: Eye;
  readonly captain: Captain;
  private quiet = 0;
  private last = 0;
  /** เวลาตั้งแต่ส่งค่าขึ้นจอครั้งก่อน */
  private since = 1;
  private readonly here = new Vector3();
  private readonly pace: Pace;

  private constructor(
    private readonly canvas: HTMLCanvasElement,
    private readonly made: Loaded,
    readonly camera: PerspectiveCamera,
  ) {
    const { world, stage } = made;
    this.stops = stopsOf(world);
    this.sub = this.launch(world.start, world.look);
    this.pace = new Pace(() => stage.relax());
    this.eye = new Eye(camera, made.model.root);
    this.captain = new Captain(made.plan, made.model, {
      hover: (hover) => setHud({ hover }),
      notice: (notice) => this.say(notice),
      place: (seat, suited) => setHud({ seat, suited }),
    });
    this.input = new HelmInput(canvas, reins(this));
    this.watch = new ResizeObserver(() => this.resize());
    this.watch.observe(canvas);
    this.resize();
    this.arrive();
    stage.renderer.setAnimationLoop((t) => this.tick(t));
  }

  static async create(canvas: HTMLCanvasElement): Promise<DiveGame> {
    const camera = new PerspectiveCamera(60, 1, 0.04, 600);
    return new DiveGame(canvas, await loadWorld(canvas, camera), camera);
  }

  private launch(...spot: [at: ArrayLike<number>, look: ArrayLike<number>]): Submarine {
    const [at, look, solids] = [...spot, this.made.world.solids].map((v) => Float32Array.from(v));
    return new Submarine(at!, look!, solids!);
  }

  /** วางยานที่จุดใหม่ หันหัวไปหาเป้า ไม่ส่งค่ามาคือกลับจุดเริ่ม */
  place(at: ArrayLike<number> = this.made.world.start, look: ArrayLike<number> = this.made.world.look): void {
    this.sub.free();
    this.sub = this.launch(at, look);
    this.arrive();
  }

  /** ถึงที่ใหม่แล้ว สร้างของรอบยานให้เต็มก่อนวาดเฟรมแรก */
  private arrive(): void {
    this.drive(0.001);
    this.view(1);
    this.made.stream.look(this.camera.position, 260);
    this.made.carpet.look(this.here, 99);
  }

  /** หันหัวยาน เรเดียน */
  swing(yaw: number, pitch: number): void {
    this.sub.turn(yaw, pitch);
  }

  toggleView(): void {
    this.cockpit(!getHud().cockpit);
  }

  /** นั่งในยานหรือมองจากข้างนอก */
  cockpit(on: boolean): void {
    setHud({ cockpit: on, hover: "" });
    this.eye.sight = 72;
    if (on) this.captain.sit(0);
    this.view(1);
  }

  /** ลุกเดินในลำ หรือกลับไปนั่งที่คนขับ */
  stand(): void {
    if (!getHud().cockpit) return this.cockpit(true);
    this.captain.sit(this.captain.seat < 0 ? 0 : -1);
  }

  toggleLamp(): void {
    this.captain.toggle("HeadLamp");
    setHud({ lamp: this.captain.settings.HeadLamp > 0.5 });
  }

  /** ของในยานที่อยู่ใต้จุดนี้ของจอ */
  under(x: number, y: number): ReturnType<Captain["find"]> {
    const r = this.canvas.getBoundingClientRect();
    return this.captain.find(this.camera, ((x - r.left) / r.width) * 2 - 1, 1 - ((y - r.top) / r.height) * 2);
  }

  private say(notice: string): void {
    setHud({ notice });
    this.quiet = 4;
  }

  toggleNight(): void {
    setHud({ night: !getHud().night });
    this.made.stage.night = getHud().night;
  }

  toggleSmooth(): void {
    detail.value = getHud().smooth ? 1 : 0.6;
    setHud({ smooth: !getHud().smooth });
  }

  private resize(): void {
    const { clientWidth: w, clientHeight: h } = this.canvas;
    if (!w || !h) return;
    this.made.stage.resize(w, h);
    this.camera.aspect = w / h;
    this.camera.updateProjectionMatrix();
  }

  private drive(dt: number): Float32Array {
    const { model, world } = this.made;
    const keys = this.input?.read() ?? REST;
    const o = this.captain.orders(keys, getHud().cockpit);
    this.sub.steer(o.thrust, o.strafe, o.lift, o.yaw, o.pitch, o.boost);
    const s = this.sub.step(dt);
    model.pose(s);
    this.captain.step(dt, s, world.edge - s[1]!, o, keys, getHud().cockpit);
    this.here.set(s[0]!, s[1]!, s[2]!);
    vessel.value.copy(this.here);
    return s;
  }

  private view(ease: number): void {
    if (this.eye.lens(getHud().cockpit)) this.captain.look(this.camera);
    else this.eye.follow(ease);
  }

  private tick(t: number): void {
    const { stage, swarm, stream, carpet } = this.made;
    const raw = this.last ? t - this.last : 16;
    this.last = t;
    const dt = Math.min(0.2, raw / 1000);
    time.value += dt;
    const s = this.drive(dt);
    this.view(1 - Math.exp(-dt * 7));
    const at = this.camera.position;
    swarm.look(at);
    stream.look(at);
    carpet.look(this.here);
    stage.water(at.length(), dt);
    // เปลี่ยนความคมล้างจอทิ้ง ต้องทำก่อนวาด ไม่งั้นจอแวบว่างหนึ่งเฟรม
    this.pace.health(raw, getHud().smooth);
    this.made.model.reflect(stage.renderer, stage.scene, getHud().cockpit);
    stage.render();
    this.since += dt;
    if (this.since > 0.12) this.report(s[7]!);
    if (this.quiet > 0 && (this.quiet -= dt) <= 0) setHud({ notice: "" });
  }

  private report(speed: number): void {
    this.since = 0;
    describe(this.made.world, this.here, speed);
    const { settings, readings } = this.captain;
    setHud({
      wet: getHud().cockpit && this.captain.wet,
      lamp: settings.HeadLamp > 0.5,
      ship: getHud().panel ? { settings, readings } : null,
    });
  }

  isInside(): boolean {
    return getHud().cockpit;
  }

  /** ข้อมูลสำหรับตรวจงาน */
  stats(): Record<string, number> {
    const { stage, swarm, stream, carpet } = this.made;
    const r = stage.renderer.info.render;
    return {
      ms: Math.round(this.pace.ms * 10) / 10,
      triangles: r.triangles,
      calls: r.calls,
      ...swarm.load,
      ...stream.load,
      ...carpet.load,
    };
  }

  dispose(): void {
    const { stage, stream, carpet } = this.made;
    stage.renderer.setAnimationLoop(null);
    this.watch.disconnect();
    this.input.dispose();
    this.captain.dispose();
    this.sub.free();
    stream.dispose();
    carpet.dispose();
    stage.renderer.dispose();
  }
}
