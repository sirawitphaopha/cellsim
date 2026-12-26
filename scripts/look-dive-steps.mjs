import { SHIP } from "./look-ship-steps.mjs";
// ข้อตรวจหน้าขับยาน แต่ละข้อวัดเป็นตัวเลขแล้วถ่ายภาพไว้ดู
const stats = (run) => run("JSON.stringify(__dive.stats())");
const hide = "document.querySelector('[aria-expanded=true]')?.click();";
/** ไปที่ชื่อในรายการ ไปที่ */
const stop =
  (file, name, { cockpit = false, zoom = 17, back = 0 } = {}) =>
  async ({ run, shot, sleep }) => {
    await run(`(() => { ${hide}
      const s = __dive.stops.find((s) => s.name === ${JSON.stringify(name)}) ?? { at: undefined, look: undefined };
      __dive.eye.distance = ${zoom}; __dive.cockpit(${cockpit});
      const far = s.at?.map((v, k) => v + (v - s.look[k]) * ${back});
      __dive.place(far, s.look); })()`);
    await sleep(1800);
    await shot(file);
    return { text: await stats(run) };
  };
/** ส่องชิ้นที่ใกล้จุดของออร์แกเนลล์นั้นที่สุด จากห้องคนขับ */
const close =
  (kind, near, away, side = 0) =>
  async ({ run, shot, sleep }) => {
    const hit = await run(`(() => { ${hide}
    const s = __dive.stops.find((s) => s.name === ${JSON.stringify(near)}) ?? { at: __dive.made.world.start, look: __dive.made.world.look };
    const p = __dive.made.swarm.find("${kind}", s.at);
    if (!p) return null;
    const u = p.up, t = Math.abs(u[1]) < 0.9 ? [u[2], 0, -u[0]] : [1, 0, 0], l = Math.hypot(...t);
    const d = u.map((v, k) => v * ${1 - side} + (t[k] / l) * ${side});
    __dive.cockpit(true);
    __dive.place(p.at.map((v, k) => v + d[k] * ${away}), p.at);
    const m = __dive.made.model.root.position;
    return Math.hypot(m.x - p.at[0], m.y - p.at[1], m.z - p.at[2]);
  })()`);
    await sleep(1500);
    await shot("near-" + kind);
    return { ok: hit !== null && Math.abs(hit - Math.abs(away)) < 3, text: `ห่าง ${hit?.toFixed(2)} m` };
  };
const where = "(() => { const p = __dive.made.model.root.position; return [p.x, p.y, p.z]; })()";
const dist = (a, b) => Math.hypot(a[0] - b[0], a[1] - b[1], a[2] - b[2]);

/** ไปที่เดิมในโหมดมืด */
const dark = (file, name, more) => async (t) => {
  await t.run("document.querySelector('canvas') && !__dive.made.stage.dark && __dive.toggleNight()");
  await t.sleep(1700);
  return stop("night-" + file, name, more)(t);
};

/** มองยานจากมุมนี้ ระยะเป็นเมตร */
const around =
  (file, yaw, up, far) =>
  async ({ run, shot, sleep }) => {
    await run(`(() => { ${hide} const g = __dive; g.cockpit(false); g.place(); const s = g.made.model.root;
      const V = g.camera.position.constructor;
      g.eye.goal = () => { const d = new V(${Math.cos(yaw) * Math.cos(up)}, ${Math.sin(up)}, ${Math.sin(yaw) * Math.cos(up)}).applyQuaternion(s.quaternion).multiplyScalar(${far}); g.eye.want.copy(s.position).add(d); g.eye.aim.copy(s.position).add(new V(-0.8, 0, 0).applyQuaternion(s.quaternion)); };
      g.view(1); })()`);
    await sleep(2600);
    await shot(file);
    await run("delete __dive.eye.goal");
    return { text: await stats(run) };
  };

export const STEPS = {
  shipFront: around("ship-out-front", 0.62, 0.3, 9.5),
  shipSide: around("ship-out-side", 1.45, 0.12, 10.5),
  shipRear: around("ship-out-rear", 2.5, 0.35, 10.5),
  shipGlass: around("ship-out-glass", 0.75, 0.5, 5.6),
  ...SHIP,
  nightStart: dark("start", "จุดเริ่ม"),
  nightNucleus: dark("nucleus", "นิวเคลียส", { back: 0.6 }),
  nightFar: dark("far", "นิวเคลียส", { back: 2.1 }),
  nightMito: dark("mito", "ไมโทคอนเดรีย"),
  nightEr: dark("er", "ร่างแหเอนโดพลาซึมแบบขรุขระ"),
  nightSkin: dark("skin", "ผิวเยื่อด้านใน"),
  nightGolgi: dark("golgi", "กอลจิคอมเพล็กซ์"),
  nightNucleolus: dark("nucleolus", "นิวคลีโอลัส", { cockpit: true }),
  nightOff: async ({ run, sleep }) => {
    await run("__dive.made.stage.dark && __dive.toggleNight()");
    await sleep(1700);
    const back = await run("import('/src/cell/material.ts').then((m) => m.night.value)");
    return { ok: back === 0, text: `ความมืดเหลือ ${back}` };
  },
  start: stop("start", "จุดเริ่ม"),
  nucleus: stop("nucleus", "นิวเคลียส"),
  nucleolus: stop("nucleolus", "นิวคลีโอลัส", { cockpit: true }),
  er: stop("er", "ร่างแหเอนโดพลาซึมแบบขรุขระ"),
  ser: stop("ser", "ร่างแหเอนโดพลาซึมแบบเรียบ"),
  golgi: stop("golgi", "กอลจิคอมเพล็กซ์"),
  mito: stop("mito", "ไมโทคอนเดรีย"),
  lysosome: stop("lysosome", "ไลโซโซม"),
  peroxisome: stop("peroxisome", "เพอร์ออกซิโซม"),
  centrosome: stop("centrosome", "เซนทริโอล"),
  skinIn: stop("skinIn", "ผิวเยื่อด้านใน"),
  skinOut: stop("skinOut", "ผิวเยื่อด้านนอก"),
  outside: stop("outside", "นอกเซลล์"),
  // มุมในห้องคนขับ มองผ่านโดมไปข้างหน้า
  cockpit: stop("cockpit", "กอลจิคอมเพล็กซ์", { cockpit: true }),
  hub: stop("hub", "เซนทริโอล", { back: 0.8 }),
  nearSpectrin: close("SpectrinJoint", "ผิวเยื่อด้านใน", -4.5),
  nearDrive: close("DriveBox", "กอลจิคอมเพล็กซ์", 5.5, 1),
  nearCrown: close("DrivePinion", "เซนทริโอล", 7, 0.6),
  nightCockpit: dark("cockpit", "ไมโทคอนเดรีย", { cockpit: true }),
  nearDna: close("Dna", "นิวคลีโอลัส", 2.2, 1),
  nearNucleosome: close("Nucleosome", "นิวคลีโอลัส", 1.8, 0.5),
  nearPolymerase: close("Polymerase", "นิวคลีโอลัส", 2.4, 1),
  nearPore: close("Pore", "จุดเริ่ม", 3.4),
  nearRibosome: close("Ribosome", "ร่างแหเอนโดพลาซึมแบบขรุขระ", 1.9, 0.8),
  nearRna: close("Rna", "จุดเริ่ม", 1.6, 1),
  nearAtp: close("AtpStator", "ไมโทคอนเดรีย", 2.2, 0.4),
  nearPit: close("Pit3", "ผิวเยื่อด้านใน", -4.5),
  nearPitOut: close("Pit1", "ผิวเยื่อด้านนอก", 4),
  nearVesicle: close("CoatedVesicle", "ผิวเยื่อด้านใน", 4.5, 1),
  nearActin: close("Actin", "ผิวเยื่อด้านใน", 2.4, 1),
  nearRope: close("Rope", "จุดเริ่ม", 2.4, 1),
  nearMyosin: close("Myosin", "กอลจิคอมเพล็กซ์", 3.4, 1),
  nearVillus: close("Microvillus", "ผิวเยื่อด้านนอก", 14, 0.75),
  nearCollagen: close("Collagen", "นอกเซลล์", 5, 1),
  nearWalker: close("Walker", "เซนทริโอล", 3, 1),

  // ชิ้นไหนกินแรงการ์ดจอมากสุดในมุมที่หนัก
  weigh: async ({ run, sleep }) => {
    const out = [];
    for (const name of ["จุดเริ่ม", "ร่างแหเอนโดพลาซึมแบบขรุขระ", "ผิวเยื่อด้านใน"]) {
      await run(
        `(() => { const s = __dive.stops.find((s) => s.name === "${name}"); __dive.cockpit(false); __dive.place(s?.at, s?.look); })()`,
      );
      await sleep(900);
      out.push(
        await run(`(() => { const o = {}; const m = __dive.made; for (const g of [m.swarm.root, m.stream.root, m.carpet.root]) for (const c of g.children) o[c.name] = (o[c.name] ?? 0) + c.geometry.index.count / 3 * c.count;
          return Object.entries(o).sort((a, b) => b[1] - a[1]).slice(0, 12).map(([k, v]) => k + " " + Math.round(v / 1000) + "k").join(", "); })()`),
      );
    }
    return { text: out.join("\n  ") };
  },

  // ขับด้วยแป้นจริง เดินหน้าแล้วต้องไปทางที่หัวชี้ ปล่อยแล้วต้องหยุด
  drive: async ({ run, key, sleep, shot }) => {
    await run(`__dive.cockpit(false); __dive.place()`);
    const a = await run(where);
    await key("KeyW", 2000);
    const b = await run(where);
    await shot("drive");
    await sleep(5000);
    const c = await run(where);
    await sleep(700);
    const d = await run(where);
    const [went, still] = [dist(a, b), dist(c, d)];
    return { ok: went > 2 && still < 0.1, text: `ไป ${went.toFixed(2)} m หยุดแล้วไหล ${still.toFixed(3)} m` };
  },
  // เร่งเข้าชนไมโทคอนเดรียทุกลำจากหกทิศ ต้องแตะผิวจริงและไม่ทะลุเนื้อ
  crash: async ({ run }) => {
    const r = await run(`(() => {
      const g = __dive, w = g.made.world, v = w.solids, R = 1.72 * w.grow, out = { hit: 0, deep: 0, runs: 0, least: 99 };
      for (let i = 0; i < v.length; i += 13) {
        if (v[i] !== 0 || Math.abs(v[i + 7] - R) > 0.02) continue;
        const A = v.slice(i + 1, i + 4), B = v.slice(i + 4, i + 7), up = v.slice(i + 9, i + 12), cut = v[i + 12];
        const mid = A.map((x, k) => (x + B[k]) / 2);
        for (const d of [[1, 0, 0], [-1, 0, 0], [0, 1, 0], [0, -1, 0], [0, 0, 1], [0, 0, -1]]) {
          g.sub.free();
          g.sub = g.launch(mid.map((x, k) => x + d[k] * 32), mid);
          let least = 99, inside = false;
          for (let t = 0; t < 120; t++) {
            g.sub.steer(1, 0, 0, 0, 0, true);
            const p = g.sub.step(0.05), ab = B.map((x, k) => x - A[k]);
            const u = Math.max(0, Math.min(1, ab.reduce((q, x, k) => q + x * (p[k] - A[k]), 0) / ab.reduce((q, x) => q + x * x, 0)));
            const e = [0, 1, 2].map((k) => p[k] - A[k] - ab[k] * u), far = Math.hypot(...e), top = e.reduce((q, x, k) => q + x * up[k], 0);
            const gap = Math.max(far - R, top - cut);
            // ลูกกลมหัวกับท้ายใน submarine.rs ชื่อ HULL
            least = Math.min(least, gap);
            if (gap < 2.4 - 0.07) inside = true;
          }
          out.runs++;
          out.least = Math.min(out.least, least);
          if (least < 2.4 + 2.6) out.hit++;
          if (inside) out.deep++;
        }
      }
      g.place();
      return out;
    })()`);
    return {
      ok: r.deep === 0 && r.hit > r.runs / 3,
      text: `ลอง ${r.runs} รอบ แตะผิว ${r.hit} ทะลุ ${r.deep} ใกล้สุด ${r.least.toFixed(3)} m`,
    };
  },
  // ขับทะลุเยื่อออกนอกเซลล์ได้ และไขมันรอบยานต้องแหวก
  pass: async ({ run, shot, sleep }) => {
    await run(
      `(() => { ${hide} __dive.cockpit(false); __dive.eye.distance = 7; const s = __dive.stops.find((s) => s.name === "ผิวเยื่อด้านใน"); __dive.place(s.look.map((v, k) => v * 0.9965), s.look.map((v) => v * 1.1)); })()`,
    );
    await sleep(1500);
    await shot("pass");
    const r = await run(
      `(() => { const g = __dive; for (let i = 0; i < 60; i++) { g.sub.steer(1, 0, 0, 0, 0, false); g.sub.step(0.05); } const p = g.sub.step(0.01); return Math.hypot(p[0], p[1], p[2]) - g.made.world.wall; })()`,
    );
    return { ok: r > 5, text: `หลังขับสามวินาทีอยู่นอกเยื่อ ${r.toFixed(1)} m` };
  },
  // ลากเมาส์ไปขวา หัวยานต้องหันขวา
  mouse: async ({ run, mouse, sleep }) => {
    await run(`__dive.place()`);
    const yaw = "__dive.made.model.root.rotation.y";
    const a = await run(yaw);
    await mouse("mousePressed", 500, 400, { clickCount: 1 });
    for (let i = 1; i <= 10; i++) await mouse("mouseMoved", 500 + i * 20, 400);
    await mouse("mouseReleased", 700, 400, { clickCount: 1 });
    await sleep(400);
    const b = await run(yaw);
    return { ok: a - b > 0.6 && a - b < 1.1, text: `หันไป ${((b - a) * 57.3).toFixed(0)} องศา` };
  },
  // ปุ่มทุกปุ่มกดได้ และเปลี่ยนสถานะจริง
  buttons: async ({ run, sleep, shot }) => {
    const click = (t) =>
      run(
        `(() => { const b = [...document.querySelectorAll("button")].find((b) => b.textContent.includes("${t}")); b?.click(); return !!b; })()`,
      );
    const seen = [];
    await run("__dive.cockpit(false)");
    await sleep(300);
    for (const [press, then] of [
      ["มองจากในยาน", "มองจากนอกยาน"],
      ["มองจากนอกยาน", "มองจากในยาน"],
      ["ปิดไฟหน้า", "เปิดไฟหน้า"],
      ["เปิดไฟหน้า", "ปิดไฟหน้า"],
      ["โหมดมืด", "โหมดสว่าง"],
      ["โหมดสว่าง", "โหมดมืด"],
      ["เน้นลื่น", "ละเอียดสุด"],
      ["ละเอียดสุด", "เน้นลื่น"],
      ["ไปที่", "นอกเซลล์"],
    ]) {
      const hit = await click(press);
      await sleep(250);
      seen.push(hit && (await run(`document.body.innerText.includes("${then}")`)));
    }
    await shot("buttons");
    await click("กอลจิคอมเพล็กซ์");
    await sleep(900);
    seen.push(await run(`document.querySelector("h1").textContent.includes("กอลจิ")`));
    return { ok: seen.every(Boolean), text: `${seen.filter(Boolean).length} จาก ${seen.length}` };
  },
  // ความเร็วจริงที่จอเต็ม แบบละเอียดสุดกับแบบเน้นลื่น
  pace: async ({ run, size, sleep }) => {
    await size(1920, 1080);
    const out = [];
    for (const smooth of [false, true]) {
      if (smooth) await run("__dive.toggleSmooth()");
      for (const name of ["จุดเริ่ม", "ไมโทคอนเดรีย", "ผิวเยื่อด้านใน"]) {
        await run(
          `(() => { const s = __dive.stops.find((s) => s.name === "${name}"); __dive.cockpit(false); __dive.place(s?.at, s?.look); })()`,
        );
        await sleep(smooth ? 7000 : 2500);
        const ms = await run(
          `new Promise((r) => { let n = 0; const t0 = performance.now(); const f = () => (++n === 24 ? r((performance.now() - t0) / 24) : requestAnimationFrame(f)); requestAnimationFrame(f); })`,
        );
        out.push(`${smooth ? "ลื่น" : "ละเอียด"} ${name} ${Math.round(1000 / ms)}`);
      }
    }
    await size(1280, 720);
    return { text: out.join(" ") };
  },
  // จอมือถือ ปุ่มกับคันโยกต้องอยู่ในจอ
  phone: async ({ run, size, sleep, shot, send }) => {
    await send("Emulation.setTouchEmulationEnabled", { enabled: true, maxTouchPoints: 5 });
    await send("Emulation.setEmulatedMedia", { features: [{ name: "pointer", value: "coarse" }] });
    await size(390, 844, true);
    await sleep(900);
    await shot("phone");
    const over = await run(
      `[...document.querySelectorAll("button, .panel")].filter((e) => { const r = e.getBoundingClientRect(); return r.width && (r.left < 0 || r.right > innerWidth || r.top < 0 || r.bottom > innerHeight); }).length`,
    );
    const clash = await run(`(() => {
      const all = [...document.querySelectorAll("button, .panel")].map((e) => [e, e.getBoundingClientRect()]).filter(([, r]) => r.width);
      let n = 0;
      all.forEach(([a, p], i) => all.slice(i + 1).forEach(([b, q]) => {
        if (!a.contains(b) && !b.contains(a) && p.left < q.right && q.left < p.right && p.top < q.bottom && q.top < p.bottom) n++;
      }));
      return n;
    })()`);
    await size(1280, 720);
    return { ok: over === 0 && clash === 0, text: `ล้นจอ ${over} ชิ้น ทับกัน ${clash} คู่` };
  },
};
