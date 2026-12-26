import { useEffect, useMemo, useRef, useState } from "react";
import type { Bench, Choice, Opened } from "./bench.ts";
import { powerOf, ROLE } from "../cell/energy.ts";
import { ENTRIES, type Entry, MATERIAL, SHELVES } from "./catalog.ts";
import { Light } from "./Light.tsx";

/** 1 นาโนเมตรที่ปั้นคือ 0.004 หน่วย ในโลกขยายอีก 100 ส่วน 24 เท่า */
const NM = 0.004;
const GROW = 100 / 24;
const shelf = (title: string): string[] => SHELVES.find((s) => s.title === title)?.list.map((x) => x.id) ?? [];
/** ชุดที่ขยายเพิ่มสี่เท่าในโลกขับยาน */
const BIGGER = new Set([
  ...shelf("สารอาหารและโมเลกุลเล็ก").filter((x) => x !== "Ldl" && x !== "Albumin"),
  ...shelf("เยื่อหุ้มเซลล์และรอบนอก").slice(0, 11),
]);
const SHIP = new Set(shelf("ยานดำน้ำ"));

const fallback = ENTRIES.get("mito")!;
const fromUrl = (): Entry => ENTRIES.get(new URLSearchParams(location.search).get("p") ?? "") ?? fallback;

function length(m: number): string {
  return m >= 1
    ? `${m.toFixed(m < 10 ? 1 : 0)} m`
    : m >= 0.01
      ? `${(m * 100).toFixed(1)} cm`
      : `${(m * 1000).toFixed(1)} mm`;
}

function sizeText(o: Opened): string {
  if (o.label) return o.label;
  const most = Math.max(...o.size);
  if (SHIP.has(o.entry.id)) return `ขนาดในโลกขับยาน ${length(most)}`;
  const nm = most / NM;
  const real = nm >= 1000 ? `${(nm / 1000).toFixed(1)} µm` : `${nm.toFixed(nm < 10 ? 2 : 0)} nm`;
  const big = BIGGER.has(o.entry.id);
  return `ด้านยาวสุด ${real} ในโลกขับยาน ${length(most * GROW * (big ? 4 : 1))}${big ? " ขยายเพิ่ม 4 เท่าให้มองเห็น" : ""}`;
}

/** บอกว่าชิ้นนี้เกี่ยวกับพลังงานอย่างไร */
function powerText(o: Opened): string {
  if (o.kinds.length) return "เครื่องที่ใช้พลังงานเท่านั้นที่มีไฟฟ้าวิ่ง";
  const e = powerOf(o.entry.id);
  return e ? `ชิ้นนี้${ROLE[e.role]} จึงมีไฟฟ้าวิ่ง` : "ชิ้นนี้ไม่ใช้พลังงานโดยตรง จึงไม่มีแสงของตัวเอง";
}

const count = (n: number): string => n.toLocaleString("en-US");

export function Workshop() {
  const canvas = useRef<HTMLCanvasElement>(null);
  const [bench, setBench] = useState<Bench | null>(null);
  const [entry, setEntry] = useState(fromUrl);
  const [open, setOpen] = useState<Opened | null>(null);
  const [choice, setChoice] = useState<Choice | null>(null);
  const [failed, setFailed] = useState(false);
  const [menu, setMenu] = useState(false);

  useEffect(() => {
    let alive = true;
    let made: Bench | null = null;
    void import("./bench.ts")
      .then(({ Bench: Table }) => {
        if (!alive || !canvas.current) return;
        made = new Table(canvas.current);
        made.onChoose = setChoice;
        if (import.meta.env.DEV) Object.assign(window, { __bench: made });
        setBench(made);
      })
      .catch((err: unknown) => {
        console.error("เปิดหน้าแยกชิ้นไม่สำเร็จ", err);
        if (alive) setFailed(true);
      });
    const back = (): void => setEntry(fromUrl());
    window.addEventListener("popstate", back);
    return () => {
      alive = false;
      made?.dispose();
      window.removeEventListener("popstate", back);
    };
  }, []);

  useEffect(() => {
    if (!bench) return;
    setOpen(null);
    setFailed(false);
    document.title = `${entry.name} หน้าแยกชิ้น`;
    bench
      .open(entry)
      .then((o) => o && setOpen(o))
      .catch((err: unknown) => {
        console.error("เปิดชิ้นนี้ไม่สำเร็จ", err);
        setFailed(true);
      });
  }, [bench, entry]);

  const go = (id: string): void => {
    const next = ENTRIES.get(id);
    setMenu(false);
    if (!next || next.id === entry.id) return;
    history.pushState(null, "", `?p=${id}`);
    setEntry(next);
  };

  return (
    <main className="grid h-full grid-cols-[17rem_1fr_21rem] overflow-hidden max-lg:grid-cols-1 max-lg:grid-rows-[1fr_minmax(0,46%)]">
      <aside
        className={`min-h-0 border-r border-line bg-paper max-lg:absolute max-lg:inset-0 max-lg:z-20 ${menu ? "" : "max-lg:hidden"}`}
      >
        <Shelves now={entry.id} go={go} close={() => setMenu(false)} />
      </aside>
      <section className="relative min-h-0 min-w-0">
        <canvas
          ref={canvas}
          tabIndex={0}
          aria-label={`${entry.name} สามมิติ ลากเพื่อหมุน กดเพื่อเลือกชิ้น`}
          className="absolute inset-0 h-full w-full cursor-grab active:cursor-grabbing"
        />
        <button
          type="button"
          className="btn btn-plain absolute top-3 left-3 shadow-md lg:hidden"
          onClick={() => setMenu(true)}
        >
          รายชื่อทั้งหมด
        </button>
        {!open && !failed && (
          <div role="status" aria-label="กำลังเปิดชิ้นนี้" className="absolute inset-0 grid place-items-center">
            <div className="skel h-48 w-48 rounded-full opacity-70" />
          </div>
        )}
        {failed && (
          <div role="alert" className="absolute inset-0 grid place-items-center p-6">
            <div className="panel px-6 py-5">
              <p className="mb-3 font-semibold">เปิดชิ้นนี้ไม่สำเร็จ ไฟล์โมเดลอาจโหลดไม่ครบ</p>
              <button type="button" className="btn btn-clay" onClick={() => location.reload()}>
                ลองเปิดใหม่
              </button>
            </div>
          </div>
        )}
      </section>
      <aside className="min-h-0 overflow-y-auto border-l border-line bg-paper px-5 py-4 max-lg:border-t max-lg:border-l-0">
        <h1 className="text-xl font-bold">{entry.name}</h1>
        <p className="mb-1 text-mute">{entry.role}</p>
        {open?.entry.id === entry.id && bench ? (
          <Tools key={entry.id} bench={bench} open={open} choice={choice} go={go} />
        ) : (
          <div aria-hidden="true" className="mt-4 space-y-3">
            <div className="skel h-5 w-4/5 rounded" />
            <div className="skel h-10 rounded" />
            <div className="skel h-40 rounded" />
          </div>
        )}
      </aside>
    </main>
  );
}

function Shelves({ now, go, close }: { now: string; go: (id: string) => void; close: () => void }) {
  const [text, setText] = useState("");
  const found = useMemo(() => {
    const t = text.trim().toLowerCase();
    if (!t) return SHELVES;
    return SHELVES.map((s) => ({
      ...s,
      list: s.list.filter((x) => `${x.name} ${x.id} ${x.role}`.toLowerCase().includes(t)),
    })).filter((s) => s.list.length);
  }, [text]);
  return (
    <div className="flex h-full flex-col">
      <div className="space-y-2 border-b border-line p-3">
        <div className="flex items-center justify-between gap-2">
          <a className="link" href="./dive.html">
            กลับไปขับยาน
          </a>
          <button type="button" className="btn btn-plain lg:hidden" onClick={close}>
            ปิดรายชื่อ
          </button>
        </div>
        <input
          type="search"
          value={text}
          onChange={(e) => setText(e.target.value)}
          placeholder="ค้นหาชื่อหรือรหัส"
          aria-label="ค้นหาชื่อหรือรหัส"
          className="h-11 w-full rounded-lg border border-line bg-white px-3"
        />
      </div>
      <nav aria-label="รายชื่อทุกชิ้น" className="min-h-0 flex-1 overflow-y-auto p-2">
        {found.map((s) => (
          <section key={s.title} className="mb-3">
            <h2 className="px-2 py-1 text-sm font-bold text-mute">{s.title}</h2>
            <ul>
              {s.list.map((x) => (
                <li key={x.id}>
                  <button
                    type="button"
                    aria-current={x.id === now ? "page" : undefined}
                    className={`shelf-row ${x.id === now ? "shelf-now" : ""}`}
                    onClick={() => go(x.id)}
                  >
                    {x.name}
                  </button>
                </li>
              ))}
            </ul>
          </section>
        ))}
        {!found.length && <p className="px-2 py-4 text-mute">ไม่พบชิ้นที่ตรงกับคำค้น</p>}
      </nav>
    </div>
  );
}

function Tools({
  bench,
  open,
  choice,
  go,
}: {
  bench: Bench;
  open: Opened;
  choice: Choice | null;
  go: (id: string) => void;
}) {
  const [spread, setSpread] = useState(0);
  const [running, setRunning] = useState(true);
  const [seen, setSeen] = useState(open.count);
  const [kinds, setKinds] = useState(open.kinds);
  const whole = open.kinds.length > 0;

  useEffect(() => {
    bench.view.running = running;
  }, [bench, running]);
  const turn = (v: number): void => {
    setSpread(v);
    bench.part(v / 100);
  };
  const hideKinds = (hidden: string[]): void => setKinds(bench.hideKinds(hidden));
  const off = kinds.filter((k) => k.hidden).map((k) => k.kind);

  return (
    <>
      <p className="text-sm text-mute">{sizeText(open)}</p>
      <p className="mb-3 text-sm">
        ถอดแยกได้ <b>{count(open.count)}</b> ชิ้น
        {!whole && seen < open.count && ` กำลังแสดง ${count(seen)} ชิ้น`}
      </p>

      <label className="block font-semibold">
        แยกชิ้นออกจากกัน
        <input
          type="range"
          min={0}
          max={100}
          value={spread}
          onChange={(e) => turn(Number(e.target.value))}
          className="mt-1 block w-full accent-clay"
        />
      </label>
      <div className="mt-2 mb-4 flex flex-wrap gap-2">
        <button
          type="button"
          className="btn btn-clay"
          onClick={() => {
            turn(0);
            bench.restore();
            if (whole) hideKinds([]);
            setSeen(open.count);
          }}
        >
          ประกอบคืน
        </button>
        <button type="button" aria-pressed={!running} className="btn btn-plain" onClick={() => setRunning(!running)}>
          {running ? "หยุดเครื่อง" : "เดินเครื่อง"}
        </button>
      </div>

      <Light bench={bench} power={powerText(open)} />

      <Chosen
        entry={open.entry}
        choice={choice}
        go={go}
        kin={(i) => bench.chooseKin(i)}
        hide={() => {
          if (choice?.type === "machine") return hideKinds([...off, choice.kind]);
          bench.hide();
          setSeen(bench.seen);
        }}
        only={() => {
          if (choice?.type === "machine") return hideKinds(kinds.map((k) => k.kind).filter((k) => k !== choice.kind));
          bench.only();
          setSeen(bench.seen);
        }}
      />

      {whole ? (
        <section>
          <h2 className="mb-1 font-bold">เครื่องที่ประกอบอยู่</h2>
          <ul>
            {kinds.map((k) => (
              <li key={k.kind} className="flex items-center gap-1 border-b border-line py-1">
                <button type="button" className="shelf-row flex-1" onClick={() => go(k.kind)}>
                  {ENTRIES.get(k.kind)?.name ?? k.kind}
                  <span className="ml-1 text-sm text-mute">{count(k.count)} ตัว</span>
                </button>
                <button
                  type="button"
                  aria-pressed={k.hidden}
                  className="btn btn-ghost px-2 text-sm"
                  onClick={() => hideKinds(k.hidden ? off.filter((x) => x !== k.kind) : [...off, k.kind])}
                >
                  {k.hidden ? "แสดง" : "ซ่อน"}
                </button>
              </li>
            ))}
          </ul>
        </section>
      ) : (
        <Groups open={open} pick={(i) => bench.chooseKin(i)} />
      )}
    </>
  );
}

/** ชิ้นส่วนแยกตามชื่อ กดแล้วเลือกทุกตัวที่ชื่อเดียวกัน */
function Groups({ open, pick }: { open: Opened; pick: (i: number) => void }) {
  const [more, setMore] = useState(false);
  const list = more ? open.groups : open.groups.slice(0, 40);
  return (
    <section>
      <h2 className="mb-1 font-bold">ชิ้นส่วนทั้งหมด</h2>
      <ul>
        {list.map((g) => (
          <li key={g.first}>
            <button type="button" className="shelf-row" onClick={() => pick(g.first)}>
              {g.name}
              <span className="ml-1 text-sm text-mute">
                {MATERIAL[g.material] ?? ""} {count(g.count)} ชิ้น
              </span>
            </button>
          </li>
        ))}
      </ul>
      {open.groups.length > 40 && (
        <button type="button" className="btn btn-plain mt-2 w-full" onClick={() => setMore(!more)}>
          {more ? "ย่อรายการ" : `แสดงอีก ${count(open.groups.length - 40)} รายการ`}
        </button>
      )}
    </section>
  );
}

function Chosen({
  entry,
  choice,
  go,
  kin,
  hide,
  only,
}: {
  entry: Entry;
  choice: Choice | null;
  go: (id: string) => void;
  kin: (i: number) => void;
  hide: () => void;
  only: () => void;
}) {
  const [copied, setCopied] = useState(false);
  useEffect(() => setCopied(false), [choice]);
  if (!choice)
    return (
      <p className="mb-4 rounded-lg border border-line bg-plaster px-3 py-2 text-sm">
        {entry.scope ? "กดที่เครื่องไหนก็ได้เพื่อดูชื่อและเปิดหน้าของมัน" : "กดที่ชิ้นไหนก็ได้เพื่อดูชื่อกับรหัส แล้วลากชิ้นที่เลือกออกมาได้"}
      </p>
    );
  const machine = choice.type === "machine";
  const name = machine ? (ENTRIES.get(choice.kind)?.name ?? choice.kind) : choice.name;
  const code = machine ? `${entry.id}/${choice.kind}-${choice.number}` : `${entry.id}-${choice.index + 1}`;
  const copy = (): void => {
    void navigator.clipboard
      .writeText(`${entry.name} รหัส ${code} ${name}`)
      .then(() => setCopied(true))
      .catch(() => setCopied(false));
  };
  return (
    <section aria-live="polite" className="mb-4 rounded-lg border-2 border-clay bg-clay-soft px-3 py-2">
      <h2 className="font-bold">{name}</h2>
      <p className="text-sm">
        {!machine && `${MATERIAL[choice.material] ?? ""} `}รหัส <b className="select-all">{code}</b>
      </p>
      <div className="mt-2 flex flex-wrap gap-2">
        <button type="button" className="btn btn-clay px-3" onClick={copy}>
          {copied ? "คัดลอกแล้ว" : "คัดลอกรหัส"}
        </button>
        {machine && (
          <button type="button" className="btn btn-plain px-3" onClick={() => go(choice.kind)}>
            เปิดหน้าของชิ้นนี้
          </button>
        )}
        {!machine && choice.kin > 1 && (
          <button type="button" className="btn btn-plain px-3" onClick={() => kin(choice.index)}>
            เลือกแบบเดียวกัน {count(choice.kin)} ชิ้น
          </button>
        )}
        <button type="button" className="btn btn-plain px-3" onClick={hide}>
          {machine ? "ซ่อนชนิดนี้" : "ซ่อน"}
        </button>
        <button type="button" className="btn btn-plain px-3" onClick={only}>
          {machine ? "ดูเฉพาะชนิดนี้" : "ดูเฉพาะที่เลือก"}
        </button>
      </div>
    </section>
  );
}
