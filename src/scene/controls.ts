export interface Handlers {
  /** ลองหยิบของตรงนี้ คืนว่าหยิบติดไหม */
  grab: (x: number, y: number) => boolean;
  carry: (x: number, y: number) => void;
  drop: () => void;
  turn: (dx: number, dy: number) => void;
  slide: (dx: number, dy: number) => void;
  zoom: (k: number) => void;
  hover: (x: number, y: number) => void;
  tap: (x: number, y: number) => void;
}

/** ขยับเกินนี้คือลาก ไม่ใช่กด */
const SLOP = 6;

type Mode = "turn" | "slide" | "carry";

/** เมาส์ นิ้ว และแป้นพิมพ์บนผืนฉาก ลากที่ว่างคือหมุน ลากโมเลกุลคือหยิบ ปุ่มขวาหรือสองนิ้วคือเลื่อน */
export class Controls {
  private readonly touches = new Map<number, { x: number; y: number }>();
  private mode: Mode = "turn";
  private moved = 0;
  private pinch = 0;
  private readonly off = new AbortController();

  constructor(
    private readonly el: HTMLCanvasElement,
    private readonly on: Handlers,
  ) {
    const signal = this.off.signal;
    el.addEventListener("pointerdown", (e) => this.down(e), { signal });
    el.addEventListener("pointermove", (e) => this.move(e), { signal });
    el.addEventListener("pointerup", (e) => this.up(e, true), { signal });
    el.addEventListener("pointercancel", (e) => this.up(e, false), { signal });
    el.addEventListener("wheel", (e) => this.wheel(e), { signal, passive: false });
    el.addEventListener("contextmenu", (e) => e.preventDefault(), { signal });
    el.addEventListener("keydown", (e) => this.key(e), { signal });
  }

  dispose(): void {
    this.off.abort();
  }

  private unit(e: PointerEvent): [number, number] {
    const r = this.el.getBoundingClientRect();
    return [((e.clientX - r.left) / r.width) * 2 - 1, 1 - ((e.clientY - r.top) / r.height) * 2];
  }

  private spread(): number {
    const [a, b] = [...this.touches.values()];
    return a && b ? Math.hypot(a.x - b.x, a.y - b.y) : 0;
  }

  private letGo(): void {
    if (this.mode === "carry") this.on.drop();
    this.mode = "turn";
  }

  private down(e: PointerEvent): void {
    this.el.setPointerCapture(e.pointerId);
    this.touches.set(e.pointerId, { x: e.clientX, y: e.clientY });
    this.pinch = this.spread();
    if (this.touches.size > 1) {
      this.letGo();
      this.mode = "slide";
      return;
    }
    this.moved = 0;
    if (e.button === 2 || e.button === 1 || e.shiftKey) this.mode = "slide";
    else this.mode = this.on.grab(...this.unit(e)) ? "carry" : "turn";
  }

  private move(e: PointerEvent): void {
    const was = this.touches.get(e.pointerId);
    if (!was) {
      this.on.hover(...this.unit(e));
      return;
    }
    const [dx, dy] = [e.clientX - was.x, e.clientY - was.y];
    this.touches.set(e.pointerId, { x: e.clientX, y: e.clientY });
    this.moved += Math.abs(dx) + Math.abs(dy);
    if (this.touches.size > 1) {
      const s = this.spread();
      this.on.zoom((s - this.pinch) * 0.004);
      this.pinch = s;
      // สองนิ้วต่างส่งเหตุการณ์ของตัวเอง แต่ละนิ้วจึงเลื่อนครึ่งเดียว
      this.on.slide(dx / 2, dy / 2);
      return;
    }
    if (this.moved <= SLOP) return;
    if (this.mode === "carry") this.on.carry(...this.unit(e));
    else if (this.mode === "slide") this.on.slide(dx, dy);
    else this.on.turn(dx, dy);
  }

  private up(e: PointerEvent, tap: boolean): void {
    const known = this.touches.delete(e.pointerId);
    this.pinch = this.spread();
    if (!known || this.touches.size) return;
    const wasSlide = this.mode === "slide";
    this.letGo();
    if (tap && !wasSlide && this.moved <= SLOP) this.on.tap(...this.unit(e));
  }

  private wheel(e: WheelEvent): void {
    e.preventDefault();
    const px = e.deltaMode === 1 ? e.deltaY * 32 : e.deltaY;
    this.on.zoom(Math.max(-0.12, Math.min(0.12, -px * 0.0009)));
  }

  private key(e: KeyboardEvent): void {
    const step = 42;
    const go = e.shiftKey ? this.on.slide : this.on.turn;
    const act: Record<string, () => void> = {
      ArrowLeft: () => go(step, 0),
      ArrowRight: () => go(-step, 0),
      ArrowUp: () => go(0, step),
      ArrowDown: () => go(0, -step),
      "+": () => this.on.zoom(0.1),
      "=": () => this.on.zoom(0.1),
      "-": () => this.on.zoom(-0.1),
      Enter: () => this.on.tap(0, 0),
    };
    const run = act[e.key];
    if (!run) return;
    e.preventDefault();
    run();
  }
}
