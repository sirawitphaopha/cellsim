import { type KeyboardEvent, type PointerEvent, useEffect, useState } from "react";
import type { Bench } from "./bench.ts";
import { DAY, type Lighting, NIGHT } from "./view.ts";

const clamp = (v: number, a: number, b: number): number => Math.max(a, Math.min(b, v));

/** แผงปรับแสง จุดบนวงกลมคือตำแหน่งไฟเมื่อมองจากหน้าจอ กลางวงคือไฟส่องตรงหน้า ขอบวงคือไฟส่องจากด้านข้าง */
export function Light({ bench, power }: { bench: Bench; power: string }) {
  const [light, setLight] = useState<Lighting>(bench.view.lighting);
  const change = (patch: Partial<Lighting>): void => setLight({ ...light, ...patch });
  useEffect(() => bench.view.shine(light), [bench, light]);

  const aim = (x: number, y: number): void => {
    const k = Math.max(1, Math.hypot(x, y));
    change({ x: x / k, y: y / k });
  };
  const drag = (e: PointerEvent<HTMLDivElement>): void => {
    if (!e.currentTarget.hasPointerCapture(e.pointerId)) return;
    const r = e.currentTarget.getBoundingClientRect();
    aim(((e.clientX - r.left) / r.width) * 2 - 1, 1 - ((e.clientY - r.top) / r.height) * 2);
  };
  const keys = (e: KeyboardEvent): void => {
    const step = { ArrowLeft: [-0.1, 0], ArrowRight: [0.1, 0], ArrowUp: [0, 0.1], ArrowDown: [0, -0.1] }[e.key];
    if (!step) return;
    e.preventDefault();
    aim(light.x + step[0]!, light.y + step[1]!);
  };
  return (
    <section aria-label="ปรับแสง" className="mb-4">
      <div className="mb-2 flex items-center justify-between gap-2">
        <h2 className="font-bold">แสง</h2>
        <button
          type="button"
          aria-pressed={light.dark}
          className="btn btn-plain"
          onClick={() =>
            setLight(light.dark ? { ...DAY, x: light.x, y: light.y } : { ...NIGHT, x: light.x, y: light.y })
          }
        >
          {light.dark ? "เปลี่ยนเป็นสว่าง" : "เปลี่ยนเป็นมืด"}
        </button>
      </div>
      <div className="flex items-center gap-4">
        <div
          role="slider"
          tabIndex={0}
          aria-label="ตำแหน่งไฟ ใช้ปุ่มลูกศรเลื่อนได้"
          aria-valuenow={Math.round((Math.atan2(light.y, light.x) * 180) / Math.PI)}
          aria-valuemin={-180}
          aria-valuemax={180}
          aria-valuetext={`ขวา ${Math.round(light.x * 100)}% บน ${Math.round(light.y * 100)}%`}
          className="light-pad"
          style={{
            background: `radial-gradient(circle at ${50 + light.x * 38}% ${50 - light.y * 38}%, #fff6dc 0%, #e6b45c 26%, #7a4a2b 68%, #3b2a22 100%)`,
          }}
          onPointerDown={(e) => {
            e.currentTarget.setPointerCapture(e.pointerId);
            drag(e);
          }}
          onPointerMove={drag}
          onKeyDown={keys}
        >
          <span className="light-dot" style={{ left: `${50 + light.x * 38}%`, top: `${50 - light.y * 38}%` }} />
        </div>
        <div className="min-w-0 flex-1 space-y-2 text-sm">
          <Slide name="ความสว่าง" value={light.power} max={200} set={(v) => change({ power: v })} />
          <Slide name="แสงรอบตัว" value={light.around} max={200} set={(v) => change({ around: v })} />
          {light.dark && <Slide name="แสงพลังงาน" value={light.glow} max={300} set={(v) => change({ glow: v })} />}
        </div>
      </div>
      <p className="mt-2 text-sm text-mute">{light.dark ? power : "ลากจุดในวงกลมเพื่อย้ายไฟ"}</p>
    </section>
  );
}

function Slide({ name, value, max, set }: { name: string; value: number; max: number; set: (v: number) => void }) {
  return (
    <label className="block">
      <span className="flex justify-between">
        {name} <b>{value}%</b>
      </span>
      <input
        type="range"
        min={0}
        max={max}
        value={value}
        className="w-full accent-clay"
        onChange={(e) => set(clamp(Number(e.target.value), 0, max))}
      />
    </label>
  );
}
