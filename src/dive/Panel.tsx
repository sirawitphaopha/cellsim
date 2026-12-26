import type { ReactNode } from "react";
import { ABOUT, type Control, CONTROLS, type Gauge, LEVERS } from "../ship/controls.ts";
import type { DiveGame } from "./game.ts";
import { setHud, useHud } from "./hud.ts";

const GROUPS = [...new Set(Object.values(ABOUT).map((a) => a.group))];
const READ: readonly (readonly [Gauge, string, string, number])[] = [
  ["depth", "ความลึก", "m", 0],
  ["speed", "ความเร็ว", "m/s", 1],
  ["rpm", "รอบเครื่อง", "rpm", 0],
  ["fuel_left", "เชื้อเพลิงซ้าย", "%", 0],
  ["fuel_right", "เชื้อเพลิงขวา", "%", 0],
  ["battery", "แบตเตอรี่", "%", 0],
  ["oxygen", "ออกซิเจน", "%", 1],
  ["carbon", "CO2", "%", 2],
  ["outside", "แรงดันน้ำข้างนอก", "atm", 1],
  ["lock", "แรงดันห้องออกน้ำ", "atm", 1],
  ["lock_water", "น้ำในห้องออกน้ำ", "%", 0],
];

/** ทุกปุ่มในลำแบบรายการ ใช้แทนการชี้ปุ่มจริงได้ทั้งแป้นพิมพ์และจอเล็ก */
export function Panel({ game }: { game: DiveGame }) {
  const now = useHud((s) => s.ship);
  if (!now) return null;
  const row = (c: Control): ReactNode => {
    const { name, does } = ABOUT[c];
    const v = now.settings[c];
    if (LEVERS.has(c))
      return (
        <label key={c} className="block py-1" title={does}>
          <span className="flex justify-between">
            {name} <b>{Math.round(v * 100)}%</b>
          </span>
          <input
            type="range"
            min={-100}
            max={100}
            step={5}
            value={Math.round(v * 100)}
            className="w-full accent-clay"
            onChange={(e) => game.captain.command(c, Number(e.target.value) / 100)}
          />
        </label>
      );
    return (
      <button
        key={c}
        type="button"
        role="switch"
        aria-checked={v > 0.5}
        title={does}
        className="shelf-row flex items-center justify-between gap-3"
        onClick={() => game.captain.toggle(c)}
      >
        {name}
        <span
          className={`rounded-md px-2 text-sm font-semibold ${v > 0.5 ? "bg-clay text-white" : "bg-line text-ink"}`}
        >
          {v > 0.5 ? "เปิด" : "ปิด"}
        </span>
      </button>
    );
  };
  return (
    <aside
      aria-label="แผงควบคุมยาน"
      className="panel absolute top-32 bottom-4 left-4 z-20 w-80 overflow-y-auto px-4 py-3 max-sm:right-4 max-sm:w-auto"
    >
      <div className="mb-2 flex items-center justify-between">
        <h2 className="text-lg font-bold">แผงควบคุม</h2>
        <button type="button" className="btn btn-plain" onClick={() => setHud({ panel: false })}>
          ปิดแผง
        </button>
      </div>
      <dl className="mb-3 grid grid-cols-2 gap-x-4 text-sm">
        {READ.map(([g, name, unit, digits]) => (
          <div key={g} className="flex justify-between gap-2 border-b border-line py-0.5">
            <dt>{name}</dt>
            <dd className="font-semibold whitespace-nowrap">
              {now.readings[g].toFixed(digits)} {unit}
            </dd>
          </div>
        ))}
      </dl>
      {GROUPS.map((g) => (
        <section key={g} className="mb-3">
          <h3 className="mb-1 font-bold text-mute">{g}</h3>
          {CONTROLS.filter((c) => ABOUT[c].group === g).map(row)}
        </section>
      ))}
    </aside>
  );
}
