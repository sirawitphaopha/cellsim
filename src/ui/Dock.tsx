import { LIGANDS } from "../game/catalog.ts";
import { type State, useGame } from "../game/store.ts";
import type { Engine } from "../scene/engine.ts";
import { Icon } from "./icons.tsx";

/** แถบล่าง เปลี่ยนตามว่าอยู่ตรงไหนของเซลล์ */
export function Dock({ engine }: { engine: Engine }) {
  const phase = useGame((s) => s.phase);
  return (
    <div className="pointer-events-none absolute inset-x-0 bottom-4 z-10 flex justify-center px-4 [&>*]:pointer-events-auto">
      {phase === "outside" && <Outside engine={engine} />}
      {phase === "gate" && <Gate engine={engine} />}
      {phase === "journey" && <Ride engine={engine} />}
      {phase === "inside" && <Inside engine={engine} />}
    </div>
  );
}

function Outside({ engine }: { engine: Engine }) {
  const notice = useGame((s) => s.notice);
  return (
    <div className="panel flex items-center gap-4 py-2 pr-2 pl-4 max-sm:flex-col">
      <p role="status" className={notice ? "font-semibold text-sea-deep" : ""}>
        {notice || "หยิบกลูโคสหรือโซเดียมลากไปใส่ช่องของมันได้ คลิกขวาแล้วลากเพื่อเลื่อนมุมมอง"}
      </p>
      <button type="button" className="btn btn-clay whitespace-nowrap" onClick={() => engine.goGate()}>
        <Icon name="door" />
        ไปที่ประตูเข้าเซลล์
      </button>
    </div>
  );
}

function Gate({ engine }: { engine: Engine }) {
  const wrong = useGame((s) => s.wrong);
  const hint = LIGANDS.find((l) => l.id === wrong);
  return (
    <div className="panel w-[640px] max-w-full px-4 py-3">
      <p className="font-semibold">เลือกโมเลกุลที่เข้าคู่กับตัวรับกลุ่มนี้</p>
      <p role="status" className={hint ? "text-clay-deep" : "text-mute"}>
        {hint ? hint.hint : "ตัวรับกลุ่มนี้พาคอเลสเตอรอลเข้าเซลล์"}
      </p>
      <div className="mt-2 flex flex-wrap items-center gap-2">
        {LIGANDS.map((l) => (
          <button
            key={l.id}
            type="button"
            className="btn btn-plain flex-1 whitespace-nowrap"
            onClick={() => engine.choose(l.id)}
          >
            {l.name}
          </button>
        ))}
        <button type="button" className="btn btn-ghost px-3 whitespace-nowrap" onClick={() => engine.leaveGate()}>
          ถอยออก
        </button>
      </div>
    </div>
  );
}

function Ride({ engine }: { engine: Engine }) {
  const caption = useGame((s) => s.caption);
  return (
    <div className="panel flex items-center gap-4 py-2 pr-2 pl-4">
      <p aria-live="polite" className="text-lg font-semibold">
        {caption}
      </p>
      <button type="button" className="btn btn-plain whitespace-nowrap" onClick={() => engine.skip()}>
        ข้าม
      </button>
    </div>
  );
}

const GOAL = 30;

function advice(s: State): string {
  if (s.atp >= GOAL) return "ครบ 30 ATP แล้ว สร้างต่อได้ตามต้องการ";
  if (s.oxygen <= 0 && s.fuel <= 0) return "กังหันต้องใช้ทั้งไพรูเวตและออกซิเจน";
  if (s.oxygen <= 0) return "ขาดออกซิเจน ลูกโซ่ขนส่งอิเล็กตรอนจึงหยุด";
  if (s.fuel <= 0) return "ขาดไพรูเวต จึงไม่มีอิเล็กตรอนป้อนเข้าลูกโซ่";
  return "โปรตอนกำลังไหลผ่านกังหัน";
}

function Inside({ engine }: { engine: Engine }) {
  const open = useGame((s) => s.roofOpen);
  const atp = useGame((s) => s.atp);
  const text = useGame(advice);
  return (
    <div className="panel flex max-w-full items-center gap-4 px-4 py-2 max-md:flex-wrap">
      {open && (
        <>
          <div className="min-w-[92px] text-center" aria-live="polite">
            <div className="text-2xl leading-8 font-semibold text-brass">{atp}</div>
            <div className="text-sm leading-5 text-mute">เป้าหมาย {GOAL} ATP</div>
          </div>
          <div className="w-[190px]">
            <Gauge label="ไพรูเวต" pick={(s) => s.fuel} color="bg-clay" />
            <Gauge label="ออกซิเจน" pick={(s) => s.oxygen} color="bg-sea" />
            <Gauge label="แรงดันโปรตอน" pick={(s) => s.gradient} color="bg-brass" />
          </div>
          <div className="w-[330px] max-w-full">
            <p className="text-sm">{text}</p>
            <div className="mt-1 flex gap-2">
              <button
                type="button"
                className="btn btn-clay flex-1 whitespace-nowrap"
                onClick={() => engine.feed("fuel")}
              >
                ส่งไพรูเวต
              </button>
              <button
                type="button"
                className="btn btn-sea flex-1 whitespace-nowrap"
                onClick={() => engine.feed("oxygen")}
              >
                ส่งออกซิเจน
              </button>
            </div>
          </div>
        </>
      )}
      {!open && <p>เปิดหลังคาไมโทคอนเดรียเพื่อดูการสร้าง ATP</p>}
      <div className={open ? "flex flex-col gap-1" : "flex gap-2"}>
        <button
          type="button"
          className={`btn whitespace-nowrap ${open ? "btn-plain" : "btn-clay"}`}
          onClick={() => engine.toggleRoof()}
        >
          <Icon name="roof" />
          {open ? "ปิดหลังคา" : "เปิดหลังคา"}
        </button>
        <button type="button" className="btn btn-plain whitespace-nowrap" onClick={() => engine.goOut()}>
          <Icon name="out" />
          ออกนอกเซลล์
        </button>
      </div>
    </div>
  );
}

function Gauge({ label, pick, color }: { label: string; pick: (s: State) => number; color: string }) {
  const v = useGame(pick);
  return (
    <div className="flex items-center gap-2 text-sm leading-6">
      <span className="w-[100px] whitespace-nowrap">{label}</span>
      <span
        role="meter"
        aria-label={label}
        aria-valuenow={Math.round(v * 100)}
        aria-valuemin={0}
        aria-valuemax={100}
        className="h-2.5 flex-1 overflow-hidden rounded-full bg-plaster"
      >
        <span className={`block h-full origin-left rounded-full ${color}`} style={{ transform: `scaleX(${v})` }} />
      </span>
    </div>
  );
}
