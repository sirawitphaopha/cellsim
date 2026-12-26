import { type PointerEvent, useEffect, useRef, useState } from "react";
import { Icon } from "../ui/icons.tsx";
import type { DiveGame } from "./game.ts";
import { setHud, useHud } from "./hud.ts";
import { Panel } from "./Panel.tsx";

export function Dive() {
  const canvas = useRef<HTMLCanvasElement>(null);
  const [game, setGame] = useState<DiveGame | null>(null);
  const phase = useHud((s) => s.phase);

  useEffect(() => {
    let alive = true;
    let made: DiveGame | null = null;
    void import("./game.ts")
      .then(({ DiveGame: Game }) => (canvas.current && alive ? Game.create(canvas.current) : null))
      .then((g) => {
        made = g;
        if (!g) return;
        if (!alive) return g.dispose();
        if (import.meta.env.DEV) Object.assign(window, { __dive: g });
        setHud({ phase: "ready" });
        setGame(g);
      })
      .catch((err: unknown) => {
        console.error("เปิดโลกขับยานไม่สำเร็จ", err);
        if (alive) setHud({ phase: "error" });
      });
    return () => {
      alive = false;
      made?.dispose();
    };
  }, []);

  return (
    <main className="relative h-full overflow-hidden">
      <canvas
        ref={canvas}
        tabIndex={0}
        aria-label="ขับยานดำน้ำในเซลล์ ใช้ W S เดินหน้าถอยหลัง A D หันซ้ายขวา ลูกศรขึ้นลงเงยหรือก้ม"
        className="absolute inset-0 h-full w-full cursor-grab active:cursor-grabbing"
      />
      {phase === "loading" && <Loading />}
      {phase === "error" && <Failed />}
      {game && phase === "ready" && (
        <>
          <Near />
          <Buttons game={game} />
          <Aboard game={game} />
          <Help />
          <TouchSticks game={game} />
        </>
      )}
    </main>
  );
}

/** ชื่อกับขนาดของชิ้นที่อยู่ใกล้ กับความเร็วของยาน */
function Near() {
  const near = useHud((s) => s.near);
  const size = useHud((s) => s.size);
  const gap = useHud((s) => s.gap);
  const part = useHud((s) => s.part);
  const outside = useHud((s) => s.outside);
  const speed = useHud((s) => s.speed);
  return (
    <div className="panel absolute top-4 left-4 z-10 max-w-[60%] px-4 py-1.5 max-sm:max-w-[calc(100%-11.5rem)] max-sm:px-3">
      <h1 className="leading-6 font-bold">{near || (outside ? "นอกเซลล์" : "ไซโทซอล")}</h1>
      <p className="text-sm leading-5 text-mute">
        {near ? size : outside ? "พลาสมา มีสารอาหารกับเส้นใยคอลลาเจน" : "น้ำในเซลล์ อัดแน่นด้วยเครื่องโปรตีน"}
        {near && gap > 0 && ` ห่าง ${gap} m`}
      </p>
      <p className="flex flex-wrap items-center gap-x-3 text-sm leading-6">
        <span className="font-semibold">ความเร็ว {speed.toFixed(1)} m/s</span>
        {part && (
          <a className="link" href={`./parts.html?p=${part}`}>
            เปิดหน้าแยกชิ้น
          </a>
        )}
      </p>
    </div>
  );
}

function Buttons({ game }: { game: DiveGame }) {
  const cockpit = useHud((s) => s.cockpit);
  const lamp = useHud((s) => s.lamp);
  const help = useHud((s) => s.help);
  const smooth = useHud((s) => s.smooth);
  const night = useHud((s) => s.night);
  return (
    <div className="absolute top-4 right-4 z-10 flex gap-2 max-sm:flex-col">
      <Travel game={game} />
      <a className="btn btn-plain shadow-md" href="./parts.html">
        ทุกชิ้นส่วน
      </a>
      <button type="button" className="btn btn-plain shadow-md" onClick={() => game.toggleView()}>
        {cockpit ? "มองจากนอกยาน" : "มองจากในยาน"}
      </button>
      <button type="button" aria-pressed={lamp} className="btn btn-plain shadow-md" onClick={() => game.toggleLamp()}>
        {lamp ? "ปิดไฟหน้า" : "เปิดไฟหน้า"}
      </button>
      <button type="button" aria-pressed={night} className="btn btn-plain shadow-md" onClick={() => game.toggleNight()}>
        {night ? "โหมดสว่าง" : "โหมดมืด"}
      </button>
      <button
        type="button"
        aria-pressed={smooth}
        className="btn btn-plain shadow-md"
        onClick={() => game.toggleSmooth()}
      >
        {smooth ? "ละเอียดสุด" : "เน้นลื่น"}
      </button>
      <button
        type="button"
        aria-expanded={help}
        className="btn btn-plain shadow-md max-sm:hidden"
        onClick={() => setHud({ help: !help })}
      >
        วิธีขับ
      </button>
    </div>
  );
}

/** ของบนจอที่มีเฉพาะตอนอยู่ในยาน ป้ายชื่อปุ่ม ข้อความจากระบบ และช่องหมวกดำน้ำ */
function Aboard({ game }: { game: DiveGame }) {
  const inside = useHud((s) => s.cockpit);
  const seat = useHud((s) => s.seat);
  const hover = useHud((s) => s.hover);
  const notice = useHud((s) => s.notice);
  const panel = useHud((s) => s.panel);
  const suited = useHud((s) => s.suited);
  const wet = useHud((s) => s.wet);
  return (
    <>
      {wet && <div aria-hidden="true" className="underwater" />}
      {inside && suited && <div aria-hidden="true" className="visor" />}
      <div
        role="status"
        className="pointer-events-none absolute inset-x-0 top-24 z-10 grid justify-items-center gap-2 px-4"
      >
        {notice && <p className="panel border-clay! px-4 py-2 font-semibold text-clay-deep">{notice}</p>}
      </div>
      {inside && hover && (
        <p className="panel pointer-events-none absolute bottom-28 left-1/2 z-10 max-w-[92%] -translate-x-1/2 px-4 py-1.5 text-sm font-semibold">
          {hover}
        </p>
      )}
      {panel && <Panel game={game} />}
      <div className="absolute right-4 bottom-4 z-10 flex gap-2 pointer-coarse:bottom-40 pointer-coarse:flex-col">
        <button
          type="button"
          aria-expanded={panel}
          className="btn btn-plain shadow-md"
          onClick={() => setHud({ panel: !panel })}
        >
          แผงควบคุม
        </button>
        {inside && suited && (
          <button type="button" className="btn btn-plain shadow-md" onClick={() => game.captain.wear(-1)}>
            ถอดชุดดำน้ำ
          </button>
        )}
        {inside && (
          <button type="button" className="btn btn-clay shadow-md" onClick={() => game.stand()}>
            {seat < 0 ? "กลับไปนั่งขับ" : "ลุกเดินในยาน"}
          </button>
        )}
      </div>
    </>
  );
}

/** รายการที่ไปได้ทันที เซลล์กว้างเกือบสามร้อยเมตร ขับเองทั้งหมดไกลเกินไป */
function Travel({ game }: { game: DiveGame }) {
  const [open, setOpen] = useState(false);
  const box = useRef<HTMLDivElement>(null);
  useEffect(() => {
    if (!open) return;
    const away = (e: globalThis.PointerEvent): void => {
      if (!box.current?.contains(e.target as Node)) setOpen(false);
    };
    const esc = (e: KeyboardEvent): void => {
      if (e.key === "Escape") setOpen(false);
    };
    window.addEventListener("pointerdown", away);
    window.addEventListener("keydown", esc);
    return () => {
      window.removeEventListener("pointerdown", away);
      window.removeEventListener("keydown", esc);
    };
  }, [open]);
  const go = (at?: number[], look?: number[]): void => {
    game.place(at, look);
    setOpen(false);
  };
  return (
    <div ref={box} className="relative">
      <button
        type="button"
        aria-expanded={open}
        className="btn btn-plain w-full shadow-md"
        onClick={() => setOpen(!open)}
      >
        <Icon name="home" />
        ไปที่
      </button>
      {open && (
        <ul className="panel absolute top-full right-0 z-20 mt-2 max-h-[70vh] w-64 overflow-y-auto p-1.5">
          <li>
            <button type="button" className="btn btn-ghost w-full justify-start px-3" onClick={() => go()}>
              จุดเริ่ม
            </button>
          </li>
          {game.stops.map((s) => (
            <li key={s.name}>
              <button
                type="button"
                className="btn btn-ghost w-full justify-start px-3 text-left"
                onClick={() => go(s.at, s.look)}
              >
                {s.name}
              </button>
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}

const KEYS: readonly (readonly [string, string])[] = [
  ["W S", "เดินหน้า ถอยหลัง"],
  ["A D", "หันซ้าย หันขวา"],
  ["ลากเมาส์", "หันหัวยาน หรือหันมองเมื่ออยู่ในยาน"],
  ["Space C", "ลอยขึ้น ดำลง"],
  ["Q E", "ไถลซ้าย ไถลขวา"],
  ["Shift", "เร่งเครื่อง"],
  ["V", "ในยาน นอกยาน"],
  ["G", "ลุกเดิน นั่งขับ"],
  ["F", "ไฟหน้า"],
  ["N", "มืด สว่าง"],
  ["ล้อเมาส์", "กล้องใกล้ ไกล ในยานคือซูมสายตา"],
];

/** วิธีขับ แถวเดียวชิดขอบล่าง หายเองเมื่อเริ่มขับ */
function Help() {
  const panel = useHud((s) => s.panel);
  const help = useHud((s) => s.help);
  const speed = useHud((s) => s.speed);
  const moving = speed > 1;
  useEffect(() => {
    if (!help || !moving) return;
    const t = window.setTimeout(() => setHud({ help: false }), 6000);
    return () => window.clearTimeout(t);
  }, [help, moving]);
  if (!help || panel) return null;
  return (
    <dl className="panel absolute bottom-4 left-4 z-10 flex w-max max-w-[calc(100%-27rem)] flex-wrap gap-x-5 gap-y-1 px-4 py-2 text-sm max-sm:hidden">
      {KEYS.map(([k, what]) => (
        <div key={k} className="flex items-center gap-2">
          <dt className="rounded-md border border-line bg-white px-2 font-semibold">{k}</dt>
          <dd>{what}</dd>
        </div>
      ))}
    </dl>
  );
}

/** คันโยกสำหรับจอสัมผัส ซ้ายขับ ขวาขึ้นลง */
function TouchSticks({ game }: { game: DiveGame }) {
  const [knob, setKnob] = useState({ x: 0, y: 0 });
  const move = (e: PointerEvent<HTMLDivElement>): void => {
    if (!e.currentTarget.hasPointerCapture(e.pointerId)) return;
    const r = e.currentTarget.getBoundingClientRect();
    const x = ((e.clientX - r.left) / r.width) * 2 - 1;
    const y = 1 - ((e.clientY - r.top) / r.height) * 2;
    const k = Math.max(1, Math.hypot(x, y));
    Object.assign(game.input.stick, { x: x / k, y: y / k });
    setKnob({ x: x / k, y: y / k });
  };
  const drop = (): void => {
    Object.assign(game.input.stick, { x: 0, y: 0 });
    setKnob({ x: 0, y: 0 });
  };
  const lift = (v: number) => ({
    onPointerDown: () => (game.input.stick.lift = v),
    onPointerUp: () => (game.input.stick.lift = 0),
    onPointerLeave: () => (game.input.stick.lift = 0),
    onPointerCancel: () => (game.input.stick.lift = 0),
  });
  return (
    <div className="pointer-events-none absolute inset-x-0 bottom-5 z-10 hidden items-end justify-between px-5 select-none pointer-coarse:flex">
      <div
        className="panel pointer-events-auto relative h-32 w-32 touch-none rounded-full"
        onPointerDown={(e) => {
          e.currentTarget.setPointerCapture(e.pointerId);
          move(e);
        }}
        onPointerMove={move}
        onPointerUp={drop}
        onPointerCancel={drop}
      >
        <span
          className="absolute top-1/2 left-1/2 h-12 w-12 rounded-full bg-clay"
          style={{
            transform: `translate(calc(-50% + ${knob.x * 38}px), calc(-50% - ${knob.y * 38}px))`,
          }}
        />
      </div>
      <div className="flex flex-col gap-2">
        <button type="button" className="btn btn-plain pointer-events-auto touch-none" {...lift(1)}>
          ลอยขึ้น
        </button>
        <button type="button" className="btn btn-plain pointer-events-auto touch-none" {...lift(-1)}>
          ดำลง
        </button>
      </div>
    </div>
  );
}

/** โครงจางกับแถบบอกว่าโหลดชิ้นส่วนไปแล้วเท่าไร */
function Loading() {
  const loaded = useHud((s) => s.loaded);
  return (
    <div
      role="progressbar"
      aria-label="กำลังเตรียมยานดำน้ำ"
      aria-valuenow={Math.round(loaded * 100)}
      className="absolute inset-0 grid place-content-center justify-items-center gap-5 bg-plaster"
    >
      <div className="skel h-28 w-72 rounded-full opacity-80" />
      <div className="h-2 w-72 overflow-hidden rounded-full bg-line">
        <div className="h-full rounded-full bg-clay" style={{ width: `${loaded * 100}%` }} />
      </div>
    </div>
  );
}

function Failed() {
  return (
    <div role="alert" className="absolute inset-0 grid place-items-center p-6">
      <div className="panel max-w-md px-6 py-5">
        <h1 className="text-lg font-bold">เปิดโลกขับยานไม่สำเร็จ</h1>
        <p className="mt-1 mb-4">ไฟล์โมเดลอาจโหลดไม่ครบ หรือเบราว์เซอร์นี้ปิดการวาดภาพสามมิติไว้</p>
        <button type="button" className="btn btn-clay" onClick={() => location.reload()}>
          ลองเปิดใหม่
        </button>
      </div>
    </div>
  );
}
