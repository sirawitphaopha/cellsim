// ข้อตรวจหน้าแยกชิ้น
const open = async ({ run, sleep }, id) => {
  await run(`history.pushState(null, "", "?p=${id}"); dispatchEvent(new PopStateEvent("popstate"))`);
  for (let i = 0; i < 80; i++) {
    await sleep(100);
    if (
      await run(
        `document.querySelector("input[type=range]") && document.title.length > 0 && !document.querySelector("[role=status]")`,
      )
    )
      break;
  }
  await sleep(700);
};
const spread = (run, v) =>
  run(
    `(() => { const r = document.querySelector("input[type=range]"); Object.getOwnPropertyDescriptor(HTMLInputElement.prototype, "value").set.call(r, ${v}); r.dispatchEvent(new Event("input", { bubbles: true })); })()`,
  );
const click = (run, t) =>
  run(
    `(() => { const b = [...document.querySelectorAll("aside button")].find((b) => b.textContent.trim().startsWith("${t}")); b?.click(); return !!b; })()`,
  );
const tap = async ({ mouse, sleep }, x, y) => {
  await mouse("mousePressed", x, y, { clickCount: 1 });
  await mouse("mouseReleased", x, y, { clickCount: 1, buttons: 0 });
  await sleep(350);
};
const chosen = (run) => run(`document.querySelector("[aria-live=polite]")?.innerText.replace(/\\n/g, " ") ?? ""`);
const shown =
  (id, v = 0) =>
  async (t) => {
    await open(t, id);
    await spread(t.run, v);
    await t.sleep(900);
    await t.shot(v ? `${id}-${v}` : id);
    return { text: await t.run(`document.querySelectorAll("aside")[1].innerText.split("\\n").slice(0, 4).join(" ")`) };
  };

const night = (id) => async (t) => {
  await open(t, id);
  await click(t.run, "เปลี่ยนเป็นมืด");
  await t.sleep(900);
  await t.shot("night-" + id);
  await click(t.run, "เปลี่ยนเป็นสว่าง");
  return { text: "" };
};

export const STEPS = {
  nightShip: night("ship"),
  nightDrive: night("drive"),
  nightCortex: night("cortex"),
  ship: shown("ship"),
  shipOut: shown("ship", 30),
  cabin: shown("SubCabin"),
  lock: shown("SubLock"),
  suit: shown("SubSuit"),
  tank: shown("SubTank"),
  engine: shown("SubEngine"),
  cortex: shown("cortex"),
  spectrin: shown("Spectrin"),
  joint: shown("SpectrinJoint"),
  ankyrin: shown("Ankyrin"),
  ezrin: shown("Ezrin"),
  drive: shown("drive"),
  crown: shown("DriveCrown"),
  bevel: shown("DriveBox"),
  nightStator: night("AtpStator"),
  nightWalker: night("Walker"),
  nightMito: night("mito"),
  nightRibosome: night("Ribosome"),
  nightPolymerase: night("Polymerase"),
  // ลากจุดไฟแล้วไฟย้ายจริง และแถบเลื่อนเปลี่ยนความสว่างจริง
  light: async (t) => {
    await open(t, "Ribosome");
    const read = "(() => { const v = __bench.view; return [v.lighting.x, v.lighting.y, v.key.intensity]; })()";
    const a = await t.run(read);
    const r = await t.run(
      `(() => { const p = document.querySelector(".light-pad"); p.scrollIntoView({ block: "center" }); const r = p.getBoundingClientRect(); return [r.left, r.top, r.width]; })()`,
    );
    const [x, y] = [r[0] + r[2] / 2, r[1] + r[2] / 2];
    await t.mouse("mousePressed", x, y, { clickCount: 1 });
    for (let i = 1; i <= 6; i++) await t.mouse("mouseMoved", x - i * 6, y + i * 3);
    await t.mouse("mouseReleased", x - 36, y + 18, { clickCount: 1, buttons: 0 });
    await t.run(
      `(() => { const r = [...document.querySelectorAll("label")].find((l) => l.textContent.includes("ความสว่าง")).querySelector("input"); Object.getOwnPropertyDescriptor(HTMLInputElement.prototype, "value").set.call(r, 180); r.dispatchEvent(new Event("input", { bubbles: true })); })()`,
    );
    await t.sleep(500);
    await t.shot("light");
    const b = await t.run(read);
    return {
      ok: b[0] < -0.4 && b[1] < 0 && b[2] > a[2] * 1.7,
      text: `${a.map((v) => v.toFixed(2))} เป็น ${b.map((v) => v.toFixed(2))}`,
    };
  },
  mito: shown("mito"),
  mitoOut: shown("mito", 45),
  nucleus: shown("nucleus"),
  ribosome: shown("Ribosome"),
  ribosomeOut: shown("Ribosome", 60),
  nucleosome: shown("Nucleosome", 35),
  dna: shown("Dna"),
  polymerase: shown("Polymerase"),
  trna: shown("Trna", 40),
  glucose: shown("Glucose"),
  atp: shown("Atp"),
  cholesterol: shown("Cholesterol"),
  triglyceride: shown("Triglyceride"),
  sodium: shown("Sodium"),
  phospholipid: shown("Phospholipid"),
  pit: shown("Pit3"),
  glut: shown("Glut"),
  pump: shown("SodiumPump"),
  channel: shown("IonChannel"),
  gpcr: shown("Gpcr"),
  integrin: shown("Integrin"),
  receptor: shown("InsulinReceptor"),
  myosin: shown("Myosin"),
  actin: shown("Actin"),
  rope: shown("Rope"),
  collagen: shown("Collagen"),
  synthase: shown("AtpStator", 50),
  ldl: shown("Ldl"),
  kinesin: shown("Walker"),

  // เปิดครบทุกหน้า ทุกหน้าต้องมีชิ้นให้ถอด และเมาส์ต้องชี้ติดอย่างน้อยหนึ่งจุด
  all: async ({ run }) => {
    const r = await run(`(async () => {
      const { ENTRIES } = await import("/src/parts/catalog.ts");
      const b = window.__bench, bad = [], blind = [], c = document.querySelector("canvas").getBoundingClientRect();
      let n = 0, pieces = 0;
      for (const e of ENTRIES.values()) {
        if (e.scope) continue;
        try {
          const o = await b.open(e);
          n++;
          pieces += o.count;
          if (!o.count || o.size.some((v) => !(v > 0)) || !o.groups.length) bad.push(e.id);
          await new Promise(requestAnimationFrame);
          let hit = false;
          for (let k = 0; k < 160 && !hit; k++) {
            const a = k * 2.4, q = Math.sqrt(k / 160) * Math.min(c.width, c.height) * 0.42;
            hit = b.piece.pick(b.view, c.left + c.width / 2 + q * Math.cos(a), c.top + c.height / 2 + q * Math.sin(a)) !== null;
          }
          if (!hit) blind.push(e.id);
        } catch (err) { bad.push(e.id + " " + err.message); }
      }
      return { n, pieces, bad, blind };
    })()`);
    return {
      ok: !r.bad.length && !r.blind.length,
      text: `เปิด ${r.n} หน้า รวม ${r.pieces} ชิ้น เสีย ${r.bad.join(" ") || 0} ชี้ไม่ติด ${r.blind.join(" ") || 0}`,
    };
  },
  // กดเลือก ลากออก ซ่อน เลือกแบบเดียวกัน แล้วประกอบคืน
  take: async (t) => {
    const { run, mouse, sleep, shot } = t;
    await open(t, "Ribosome");
    await click(run, "หยุดเครื่อง");
    const spot = await run(
      `(() => { const r = document.querySelector("canvas").getBoundingClientRect(); return [r.left + r.width * 0.5, r.top + r.height * 0.52]; })()`,
    );
    await tap(t, ...spot);
    const first = await chosen(run);
    const at = `(() => { const b = __bench, v = b.piece.where(b.picked[0]); return [v.x, v.y, v.z]; })()`;
    const a = await run(at);
    await mouse("mousePressed", spot[0], spot[1], { clickCount: 1 });
    for (let i = 1; i <= 12; i++) await mouse("mouseMoved", spot[0] + i * 20, spot[1] - i * 8);
    await mouse("mouseReleased", spot[0] + 240, spot[1] - 96, { clickCount: 1, buttons: 0 });
    await sleep(300);
    const b = await run(at);
    await shot("take");
    const pulled = Math.hypot(...a.map((v, i) => v - b[i]));
    await click(run, "ซ่อน");
    await sleep(200);
    const left = await run(`[__bench.seen, __bench.piece.count]`);
    await click(run, "ประกอบคืน");
    await sleep(200);
    const back = await run(`__bench.seen === __bench.piece.count`);
    return {
      ok: /รหัส Ribosome-\d+/.test(first) && pulled > 0.3 && left[1] - left[0] === 1 && back,
      text: `เลือกได้ ${first.slice(0, 60)} ดึงออก ${pulled.toFixed(2)} ซ่อนแล้วเหลือ ${left[0]} จาก ${left[1]} ประกอบคืน ${back}`,
    };
  },
  // หน้าออร์แกเนลล์ กดเครื่องแล้วไปหน้าของมันได้
  machine: async (t) => {
    const { run, shot, sleep } = t;
    await open(t, "mito");
    const c = await run(
      `(() => { const r = document.querySelector("canvas").getBoundingClientRect(); return [r.left, r.top, r.width, r.height]; })()`,
    );
    let text = "";
    for (let k = 0; k < 12 && !text.includes("เปิดหน้า"); k++) {
      await tap(t, c[0] + c[2] * (0.4 + 0.02 * k), c[1] + c[3] * (0.42 + 0.015 * k));
      text = await chosen(run);
    }
    await shot("machine");
    await click(run, "เปิดหน้าของชิ้นนี้");
    await sleep(1500);
    const now = await run(`[location.search, document.querySelector("h1").textContent].join(" ")`);
    return { ok: text.includes("รหัส mito/") && !now.includes("p=mito"), text: `${text.slice(0, 50)} ไปที่ ${now}` };
  },
  search: async (t) => {
    const { run, sleep } = t;
    await run(
      `(() => { const i = document.querySelector("input[type=search]"); Object.getOwnPropertyDescriptor(HTMLInputElement.prototype, "value").set.call(i, "ฟิลาเมนต์"); i.dispatchEvent(new Event("input", { bubbles: true })); })()`,
    );
    await sleep(250);
    const n = await run(`document.querySelectorAll("nav button").length`);
    return { ok: n >= 4 && n < 20, text: `พบ ${n} หน้า` };
  },
  phone: async (t) => {
    const { run, size, sleep, shot } = t;
    await size(390, 844, true);
    await open(t, "Glucose");
    await sleep(600);
    await shot("phone");
    const over = await run(
      `document.documentElement.scrollWidth > innerWidth || [...document.querySelectorAll("button, h1, input")].some((e) => { const r = e.getBoundingClientRect(); return r.width && (r.left < -1 || r.right > innerWidth + 1); })`,
    );
    await size(1280, 720);
    return { ok: !over, text: over ? "มีของล้นด้านข้าง" : "ไม่ล้น" };
  },
};
