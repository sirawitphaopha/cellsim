/** คำสั่งขับที่ส่งให้ยาน ทุกค่าอยู่ระหว่างลบหนึ่งถึงหนึ่ง */
export interface Orders {
  thrust: number;
  strafe: number;
  lift: number;
  yaw: number;
  pitch: number;
  boost: boolean;
}

export interface Hooks {
  /** กดลง คืนจริงเมื่อจับของในยานไว้ */
  press: (x: number, y: number) => void;
  /** ลากเมาส์หรือนิ้ว หน่วยเป็นจุดภาพ */
  turn: (dx: number, dy: number) => void;
  /** ปล่อย `tap` คือกดแล้วปล่อยที่เดิม */
  release: (tap: boolean, x: number, y: number) => void;
  /** เลื่อนเมาส์โดยไม่กด */
  hover: (x: number, y: number) => void;
  stand: () => void;
  zoom: (k: number) => void;
  view: () => void;
  lamp: () => void;
  night: () => void;
}

const DRIVE = new Set([
  "KeyW",
  "KeyS",
  "KeyA",
  "KeyD",
  "KeyQ",
  "KeyE",
  "KeyC",
  "Space",
  "ShiftLeft",
  "ShiftRight",
  "ArrowUp",
  "ArrowDown",
  "ArrowLeft",
  "ArrowRight",
]);

/** แป้นพิมพ์ เมาส์ และคันโยกบนจอสัมผัส อ่านตำแหน่งปุ่มจริง จึงใช้ได้แม้แป้นเป็นภาษาไทย */
export class HelmInput {
  /** คันโยกบนจอ หันซ้ายขวา กับ เดินหน้าถอยหลัง */
  readonly stick = { x: 0, y: 0, lift: 0 };
  private readonly down = new Set<string>();
  private readonly off = new AbortController();
  private drag: number | null = null;
  private last = { x: 0, y: 0 };
  private moved = 0;

  constructor(el: HTMLCanvasElement, on: Hooks) {
    const signal = this.off.signal;
    window.addEventListener(
      "keydown",
      (e) => {
        if (e.ctrlKey || e.metaKey || e.altKey) return;
        // ปุ่มบนจอที่เลือกอยู่ต้องกดด้วยแป้นเว้นวรรคได้ตามปกติ
        if (e.code === "Space" && e.target instanceof HTMLButtonElement) return;
        if (DRIVE.has(e.code)) {
          this.down.add(e.code);
          e.preventDefault();
        }
        if (e.repeat) return;
        if (e.code === "KeyV") on.view();
        if (e.code === "KeyF") on.lamp();
        if (e.code === "KeyG") on.stand();
        if (e.code === "KeyN") on.night();
      },
      { signal },
    );
    window.addEventListener("keyup", (e) => this.down.delete(e.code), {
      signal,
    });
    window.addEventListener("blur", () => this.down.clear(), { signal });
    el.addEventListener(
      "pointerdown",
      (e) => {
        if (this.drag !== null) return;
        this.drag = e.pointerId;
        this.last = { x: e.clientX, y: e.clientY };
        this.moved = 0;
        el.setPointerCapture(e.pointerId);
        on.press(e.clientX, e.clientY);
      },
      { signal },
    );
    el.addEventListener(
      "pointermove",
      (e) => {
        if (this.drag === null && e.pointerType === "mouse") on.hover(e.clientX, e.clientY);
        if (e.pointerId !== this.drag) return;
        this.moved += Math.abs(e.clientX - this.last.x) + Math.abs(e.clientY - this.last.y);
        on.turn(e.clientX - this.last.x, e.clientY - this.last.y);
        this.last = { x: e.clientX, y: e.clientY };
      },
      { signal },
    );
    const release = (e: PointerEvent): void => {
      if (e.pointerId !== this.drag) return;
      this.drag = null;
      on.release(this.moved < 7 && e.type === "pointerup", e.clientX, e.clientY);
    };
    el.addEventListener("pointerup", release, { signal });
    el.addEventListener("pointercancel", release, { signal });
    el.addEventListener("contextmenu", (e) => e.preventDefault(), { signal });
    el.addEventListener(
      "wheel",
      (e) => {
        e.preventDefault();
        on.zoom(Math.max(-0.3, Math.min(0.3, (e.deltaMode === 1 ? e.deltaY * 32 : e.deltaY) * 0.0015)));
      },
      { signal, passive: false },
    );
  }

  private axis(plus: string, minus: string): number {
    return Number(this.down.has(plus)) - Number(this.down.has(minus));
  }

  read(): Orders {
    return {
      thrust: this.axis("KeyW", "KeyS") + this.stick.y,
      strafe: this.axis("KeyE", "KeyQ"),
      lift: this.axis("Space", "KeyC") + this.stick.lift,
      yaw: this.axis("KeyA", "KeyD") + this.axis("ArrowLeft", "ArrowRight") - this.stick.x,
      pitch: this.axis("ArrowUp", "ArrowDown"),
      boost: this.down.has("ShiftLeft") || this.down.has("ShiftRight"),
    };
  }

  dispose(): void {
    this.off.abort();
  }
}
