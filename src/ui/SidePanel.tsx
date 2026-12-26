import { PARTS, partOf } from "../game/catalog.ts";
import { setState, useGame } from "../game/store.ts";
import { Icon } from "./icons.tsx";

const close = (): void => setState({ selected: null, album: false });

/** แผงขวา ข้อมูลของชิ้นที่กด หรือสมุดสะสม แสดงทีละอย่าง */
export function SidePanel() {
  const selected = useGame((s) => s.selected);
  const album = useGame((s) => s.album);
  if (!selected && !album) return null;
  return (
    <aside
      aria-label={album ? "สมุดสะสม" : "ข้อมูลส่วนประกอบ"}
      className="panel absolute top-[72px] right-4 z-10 flex max-h-[calc(100%-88px)] w-[330px] max-w-[calc(100%-32px)] flex-col"
    >
      {album ? <Album /> : selected && <Info />}
    </aside>
  );
}

function Head({ title, note }: { title: string; note: string }) {
  return (
    <div className="flex items-start gap-2 border-b border-line py-3 pr-2 pl-4">
      <div className="min-w-0 flex-1">
        <h2 className="text-lg leading-7 font-bold">{title}</h2>
        <p className="text-sm text-mute">{note}</p>
      </div>
      <button type="button" className="btn btn-ghost" aria-label="ปิดแผงนี้" onClick={close}>
        <Icon name="close" />
      </button>
    </div>
  );
}

function Info() {
  const id = useGame((s) => s.selected);
  if (!id) return null;
  const part = partOf(id);
  return (
    <>
      <Head title={part.name} note={part.english} />
      <div className="overflow-y-auto overscroll-contain px-4 py-3">
        <h3 className="text-sm font-semibold text-sea">หน้าที่</h3>
        <p className="mb-3">{part.job}</p>
        <h3 className="text-sm font-semibold text-clay">มองแบบสิ่งก่อสร้าง</h3>
        <p>{part.build}</p>
      </div>
    </>
  );
}

function Album() {
  const found = useGame((s) => s.found);
  return (
    <>
      <Head title="สมุดสะสม" note={`พบแล้ว ${found.length} จาก ${PARTS.length} ชิ้น`} />
      <ul className="flex flex-col gap-2 overflow-y-auto overscroll-contain p-3">
        {PARTS.map((p) =>
          found.includes(p.id) ? (
            <li key={p.id}>
              <button
                type="button"
                className="row-found flex w-full items-center gap-3 rounded-lg px-3 py-2 text-left"
                onClick={() => setState({ selected: p.id, album: false })}
              >
                <span className="text-sea">
                  <Icon name="check" />
                </span>
                <span>
                  <span className="block leading-6 font-semibold">{p.name}</span>
                  <span className="block text-sm leading-5 text-mute">{p.english}</span>
                </span>
              </button>
            </li>
          ) : (
            <li
              key={p.id}
              className="flex items-center gap-3 rounded-lg border border-dashed border-line px-3 py-2 text-mute"
            >
              <Icon name="lock" />
              <span>
                <span className="block leading-6 font-semibold">ยังไม่พบ</span>
                <span className="block text-sm leading-5">{p.where}</span>
              </span>
            </li>
          ),
        )}
      </ul>
    </>
  );
}
