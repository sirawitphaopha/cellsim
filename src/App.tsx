import { useEffect, useRef, useState } from "react";
import { PARTS } from "./game/catalog.ts";
import { getState, setState, useGame } from "./game/store.ts";
import type { Engine } from "./scene/engine.ts";
import { Dock } from "./ui/Dock.tsx";
import { SidePanel } from "./ui/SidePanel.tsx";
import { Icon } from "./ui/icons.tsx";

export function App() {
  const canvas = useRef<HTMLCanvasElement>(null);
  const [engine, setEngine] = useState<Engine | null>(null);
  const phase = useGame((s) => s.phase);

  useEffect(() => {
    let alive = true;
    let made: Engine | null = null;
    // โค้ดของฉากก้อนใหญ่ โหลดหลังจากหน้าแรกขึ้นแล้ว
    void import("./scene/engine.ts")
      .then(({ Engine: Scene }) => (canvas.current && alive ? Scene.create(canvas.current) : null))
      .then((e) => {
        made = e;
        if (!e) return;
        if (!alive) return e.dispose();
        if (import.meta.env.DEV) Object.assign(window, { __cell: e, __state: getState });
        setEngine(e);
      })
      .catch((err: unknown) => {
        console.error("เปิดฉากสามมิติไม่สำเร็จ", err);
        if (alive) setState({ phase: "error" });
      });
    const esc = (e: KeyboardEvent): void => {
      if (e.key === "Escape") setState({ selected: null, album: false });
    };
    window.addEventListener("keydown", esc);
    return () => {
      alive = false;
      made?.dispose();
      window.removeEventListener("keydown", esc);
    };
  }, []);

  return (
    <main className="relative h-full overflow-hidden">
      <canvas
        ref={canvas}
        tabIndex={0}
        aria-label="ฉากเซลล์สัตว์สามมิติ ใช้ปุ่มลูกศรเพื่อหมุน และปุ่มบวกหรือลบเพื่อเข้าออก"
        className="absolute inset-0 h-full w-full"
      />
      {phase === "loading" && <Loading />}
      {phase === "error" && <Failed />}
      {engine && phase !== "error" && (
        <>
          <TopBar />
          <Zoom engine={engine} />
          <SidePanel />
          <Dock engine={engine} />
        </>
      )}
    </main>
  );
}

const PLACE: Record<string, string> = {
  outside: "ในสารน้ำนอกเซลล์",
  gate: "หน้าประตูเข้าเซลล์",
  journey: "กำลังผ่านเยื่อหุ้มเซลล์",
  inside: "ข้างในเซลล์",
};

function TopBar() {
  const phase = useGame((s) => s.phase);
  const count = useGame((s) => s.found.length);
  const album = useGame((s) => s.album);
  const hover = useGame((s) => s.hover);
  return (
    <header className="pointer-events-none absolute inset-x-0 top-0 z-10 flex items-start justify-between gap-3 p-4">
      <div className="panel px-4 py-1.5">
        <h1 className="leading-6 font-bold">เซลล์สัตว์</h1>
        <p className="text-sm leading-5 text-mute">{hover || PLACE[phase]}</p>
      </div>
      <button
        type="button"
        aria-pressed={album}
        className="btn btn-plain pointer-events-auto shadow-md"
        onClick={() => setState({ album: !album, selected: null })}
      >
        <Icon name="book" />
        สมุดสะสม พบ {count} จาก {PARTS.length}
      </button>
    </header>
  );
}

function Zoom({ engine }: { engine: Engine }) {
  const phase = useGame((s) => s.phase);
  const zoom = useGame((s) => s.zoom);
  if (phase !== "outside" && phase !== "inside") return null;
  return (
    <div className="panel absolute top-1/2 left-4 z-10 flex -translate-y-1/2 flex-col items-center p-1 max-sm:top-1/3">
      <button type="button" className="btn btn-ghost" aria-label="เข้าใกล้" onClick={() => engine.zoomBy(0.2)}>
        <Icon name="plus" />
      </button>
      <div className="relative h-24 w-1.5 rounded-full bg-plaster" aria-hidden="true">
        <span
          className="absolute left-1/2 h-3.5 w-3.5 -translate-x-1/2 rounded-full bg-clay"
          style={{ bottom: `calc(${zoom * 100}% - ${zoom * 14}px)` }}
        />
      </div>
      <button type="button" className="btn btn-ghost" aria-label="ถอยออก" onClick={() => engine.zoomBy(-0.2)}>
        <Icon name="minus" />
      </button>
      <button type="button" className="btn btn-ghost" aria-label="กลับมุมมองเริ่มต้น" onClick={() => engine.home()}>
        <Icon name="home" />
      </button>
    </div>
  );
}

function Loading() {
  return (
    <div role="status" aria-label="กำลังเตรียมเซลล์" className="absolute inset-0 grid place-items-center">
      <div className="skel aspect-square h-[62%] rounded-full opacity-80" />
    </div>
  );
}

function Failed() {
  return (
    <div role="alert" className="absolute inset-0 grid place-items-center p-6">
      <div className="panel max-w-md px-6 py-5">
        <h1 className="text-lg font-bold">เปิดฉากสามมิติไม่สำเร็จ</h1>
        <p className="mt-1 mb-4">ไฟล์โมเดลอาจโหลดไม่ครบ หรือเบราว์เซอร์นี้ปิดการวาดภาพสามมิติไว้</p>
        <button type="button" className="btn btn-clay" onClick={() => location.reload()}>
          ลองเปิดใหม่
        </button>
      </div>
    </div>
  );
}
