import { PerspectiveCamera, Vector3 } from "three";
import { Submarine } from "../wasm/pkg/cell_wasm.js";
import { getHud, setHud } from "./hud.ts";
import { HelmInput } from "./helm.ts";
import { loadWorld, type Sight, type World } from "./load.ts";
import { detail, time } from "./material.ts";
import type { Stage } from "./stage.ts";
import type { SubModel } from "./sub.ts";
import type { Swarm } from "./swarm.ts";

const HOME_LOOK = [7, -7, 14];
const TURN = 0.0042;
export class DiveGame {
  readonly camera = new PerspectiveCamera(60, 1, 0.03, 90);
  readonly input: HelmInput;
  private sub: Submarine;
  private readonly watch: ResizeObserver;
  private distance = 5.2;
  private last = 0;
  private slow = 0;
  private frame = 0;
  private readonly want = new Vector3();
  private readonly aim = new Vector3();
  private readonly ahead = new Vector3();
  private readonly here = new Vector3();
  /** เวลาที่ใช้ต่อเฟรมเฉลี่ย มิลลิวินาที */
  pace = 16;

  private constructor(
    private readonly canvas: HTMLCanvasElement,
    private readonly world: World,
    private readonly stage: Stage,
    private readonly swarm: Swarm,
    private readonly model: SubModel,
  ) {
    this.sub = this.launch(world.start, HOME_LOOK);
    this.input = new HelmInput(canvas, {
      turn: (dx, dy) => this.sub.turn(-dx * TURN, -dy * TURN),
      zoom: (k) => (this.distance = Math.max(2.6, Math.min(16, this.distance * (1 + k)))),
      view: () => this.toggleView(),
      lamp: () => this.toggleLamp(),
    });
    this.watch = new ResizeObserver(() => this.resize());
    this.watch.observe(canvas);
    this.resize();
    this.drive(0);
    this.snap();
    stage.renderer.setAnimationLoop((t) => this.tick(t));
  }

  static async create(canvas: HTMLCanvasElement): Promise<DiveGame> {
    const { world, stage, swarm, model } = await loadWorld(canvas);
    return new DiveGame(canvas, world, stage, swarm, model);
  }

  private launch(at: ArrayLike<number>, look: ArrayLike<number>): Submarine {
    return new Submarine(Float32Array.from(at), Float32Array.from(look), Float32Array.from(this.world.solids));
  }

  /** วางยานที่จุดใหม่ หันหัวไปหาเป้า ไม่ส่งค่ามาคือกลับจุดเริ่ม */
  place(at: ArrayLike<number> = this.world.start, look: ArrayLike<number> = HOME_LOOK): void {
    this.sub.free();
    this.sub = this.launch(at, look);
    this.drive(0);
    this.snap();
  }

  toggleView(): void {
    this.cockpit(!getHud().cockpit);
  }

  /** นั่งในยานหรือมองจากข้างนอก */
  cockpit(on: boolean): void {
    setHud({ cockpit: on });
    this.model.glass = !on;
    this.snap();
  }

  toggleLamp(): void {
    setHud({ lamp: !getHud().lamp });
    this.model.light = getHud().lamp;
  }

  private resize(): void {
    const { clientWidth: w, clientHeight: h } = this.canvas;
    if (!w || !h) return;
    this.stage.resize(w, h);
    this.camera.aspect = w / h;
    this.camera.updateProjectionMatrix();
  }

  private drive(dt: number): Float32Array {
    const o = this.input?.read();
    if (o) this.sub.steer(o.thrust, o.strafe, o.lift, o.yaw, o.pitch, o.boost);
    const s = this.sub.step(dt);
    this.model.pose(s);
    this.here.set(s[0]!, s[1]!, s[2]!);
    this.model.root.updateMatrixWorld();
    this.ahead.set(1, 0, 0).transformDirection(this.model.root.matrixWorld);
    return s;
  }

  /** จุดที่กล้องควรอยู่ ในห้องคนขับหรือตามหลังยาน */
  private goal(): void {
    if (getHud().cockpit) {
      this.want.set(0.36, 0.1, 0).applyMatrix4(this.model.root.matrixWorld);
      this.aim.copy(this.want).addScaledVector(this.ahead, 4);
      return;
    }
    this.want.copy(this.here).addScaledVector(this.ahead, -this.distance);
    this.want.y += this.distance * 0.34;
    const wall = this.world.wall - 0.6;
    if (this.want.length() > wall) this.want.setLength(wall);
    this.aim.copy(this.here).addScaledVector(this.ahead, 5);
  }

  /** กล้องไปที่หมายทันที */
  private snap(): void {
    this.goal();
    this.camera.position.copy(this.want);
    this.look();
  }

  private look(): void {
    const fov = getHud().cockpit ? 78 : 60;
    if (this.camera.fov !== fov) {
      this.camera.fov = fov;
      this.camera.updateProjectionMatrix();
    }
    this.camera.lookAt(this.aim);
  }

  private tick(t: number): void {
    const raw = this.last ? t - this.last : 16;
    this.last = t;
    const dt = Math.min(0.1, raw / 1000);
    time.value += dt;
    const s = this.drive(dt);
    this.goal();
    if (getHud().cockpit) this.camera.position.copy(this.want);
    else this.camera.position.lerp(this.want, 1 - Math.exp(-dt * 7));
    this.look();
    this.swarm.look(this.camera.position);
    // เปลี่ยนความคมล้างจอทิ้ง ต้องทำก่อนวาด ไม่งั้นจอแวบว่างหนึ่งเฟรม
    this.health(raw);
    this.stage.renderer.render(this.stage.scene, this.camera);
    if (this.frame++ % 10 === 0) this.report(s[7]!);
  }

  private health(raw: number): void {
    if (raw > 250) return;
    this.pace += (raw - this.pace) * 0.05;
    // วาดไม่ทันลดระยะเห็นรายละเอียดก่อน ยังไม่พอจึงลดความคม เหลือแรงค่อยเพิ่มคืน
    this.slow = this.pace > 30 ? this.slow + 1 : this.pace < 19 ? this.slow - 1 : 0;
    if (this.slow > 24) {
      this.slow = 0;
      if (detail.value > 0.72) detail.value -= 0.08;
      else this.stage.relax();
    } else if (this.slow < -90) {
      this.slow = 0;
      detail.value = Math.min(1, detail.value + 0.05);
    }
  }

  private report(speed: number): void {
    let best: Sight | null = null;
    let gap = 7;
    for (const v of this.world.sights) {
      const d = Math.hypot(v.at[0] - this.here.x, v.at[1] - this.here.y, v.at[2] - this.here.z) - v.reach;
      // ของที่ซ้อนอยู่ข้างในมาก่อนของใหญ่ที่ครอบอยู่
      if (d < gap && (d > 0 || !best || v.reach < best.reach)) [best, gap] = [v, Math.max(0, d)];
    }
    setHud({
      speed: Math.round(speed * 10) / 10,
      near: best?.name ?? "",
      size: best?.size ?? "",
      gap: Math.round(gap),
    });
  }

  /** ข้อมูลสำหรับตรวจงาน */
  stats(): Record<string, number> {
    const r = this.stage.renderer.info.render;
    return {
      ms: Math.round(this.pace * 10) / 10,
      triangles: r.triangles,
      calls: r.calls,
      detail: Math.round(detail.value * 100) / 100,
      ...this.swarm.load,
    };
  }

  dispose(): void {
    this.stage.renderer.setAnimationLoop(null);
    this.watch.disconnect();
    this.input.dispose();
    this.sub.free();
    this.stage.renderer.dispose();
  }
}
