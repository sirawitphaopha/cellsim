// ข้อตรวจในยานดำน้ำ มุมมองคนนั่ง คนเดิน และทุกปุ่ม
const inside = `
  const c = __dive.captain, m = __dive.made.model, v = c.vessel;
  if (!document.querySelector("h1")) throw new Error("ไม่มีหน้า");
  if (!__dive.isInside()) __dive.cockpit(true);`;
/** นั่งที่นั่งนี้แล้วมองทางนี้ */
const sit =
  (file, seat, yaw, pitch, more = "") =>
  async ({ run, shot, sleep }) => {
    await run(`(() => { ${inside} c.sit(${seat}); c.face(${yaw}, ${pitch}); ${more} })()`);
    await sleep(2600);
    await shot(file);
    return { text: "" };
  };
/** ยืนตรงนี้แล้วมองทางนี้ */
const stand =
  (file, x, z, yaw, pitch, more = "") =>
  async ({ run, shot, sleep }) => {
    await run(`(() => { ${inside} c.sit(-1); v.stand(${x}, ${z}); c.face(${yaw}, ${pitch}); ${more} })()`);
    await sleep(2600);
    await shot(file);
    return { text: "" };
  };
const night =
  (on) =>
  async ({ run, sleep }) => {
    await run(`__dive.made.stage.dark !== ${on} && __dive.toggleNight()`);
    await sleep(1700);
    return { text: "" };
  };

export const SHIP = {
  seatFront: sit("ship-seat", 0, 0, -0.16),
  seatDash: sit("ship-dash", 0, -0.35, -0.5),
  dials: async (t) => {
    await sit("ship-dials", 0, 0.02, -0.42, "__dive.eye.sight = 26;")(t);
    await t.run("__dive.eye.sight = 72");
    return { text: "" };
  },
  seatRight: sit("ship-right", 1, 0.2, -0.45),
  seatBack: sit("ship-back", 2, -0.25, -0.12),
  seatUp: sit("ship-up", 0, -0.5, 0.75),
  aisle: stand("ship-aisle", -0.35, 0, 0, -0.16),
  aisleBack: stand("ship-aisle-back", 1.6, 0, Math.PI, -0.12),
  lockIn: stand("ship-lock", -0.95, 0, Math.PI - 0.35, -0.12),
  lockPanel: stand("ship-lock-panel", -1.83, 0.25, -Math.PI / 2, -0.08),
  lockSuits: stand("ship-suits", -1.83, 0.4, 0.95, -0.12),
  chart: sit("ship-chart", 2, 0.75, -0.6),
  engineIn: stand("ship-engine", -3.2, 0, Math.PI, -0.22),
  engineSide: stand("ship-engine-side", -3.8, -0.1, Math.PI / 2, -0.2),
  enginePanel: stand("ship-engine-panel", -3.75, 0.1, -Math.PI / 2, -0.1),

  // ยืนหน้าปุ่มทุกตัว ชี้แล้วต้องเจอตัวนั้น กดแล้วค่าต้องเปลี่ยนหรือระบบบอกเหตุผล
  // แผงหน้าคนขับต้องไม่จ้า วัดจากภาพที่ตาคนขับเห็น ทั้งสว่างและมืด
  glare: async ({ run, sleep, shot, send }) => {
    const read = async () => {
      const png = (
        await send("Page.captureScreenshot", {
          format: "png",
          clip: { x: 380, y: 340, width: 860, height: 220, scale: 1 },
        })
      ).result.data;
      return run(`(async () => { const i = new Image(); i.src = "data:image/png;base64,${png}"; await i.decode();
        const c = document.createElement("canvas"); c.width = i.width; c.height = i.height; const g = c.getContext("2d"); g.drawImage(i, 0, 0);
        const d = g.getImageData(0, 0, c.width, c.height).data; let hot = 0, sum = 0; const n = d.length / 4;
        for (let k = 0; k < d.length; k += 4) { const l = 0.2126 * d[k] + 0.7152 * d[k + 1] + 0.0722 * d[k + 2]; sum += l; if (l > 235) hot++; }
        return [sum / n, (hot / n) * 100]; })()`);
    };
    const go = async (dark) => {
      await run(
        `(() => { ${inside} document.querySelector("dl")?.style.setProperty("display", "none"); if (__dive.made.stage.dark !== ${dark}) __dive.toggleNight(); c.sit(0); c.face(-0.3, -0.42); })()`,
      );
      await sleep(3000);
      await shot(dark ? "ship-glare-night" : "ship-glare-day");
      return read();
    };
    const [day, dusk] = [await go(false), await go(true)];
    await run("__dive.toggleNight()");
    await sleep(1700);
    return {
      ok: day[1] < 1 && dusk[1] < 0.1 && dusk[0] < 60,
      text: `กลางวันสว่างเฉลี่ย ${day[0].toFixed(0)} จุดจ้า ${day[1].toFixed(2)}% ตอนมืด ${dusk[0].toFixed(0)} จุดจ้า ${dusk[1].toFixed(2)}% (เต็ม 255)`,
    };
  },
  controls: async ({ run }) => {
    const r = await run(`(() => { ${inside}
      const cam = __dive.camera, plan = __dive.made.plan, miss = [], dead = [], kinds = new Set();
      const V = cam.position.constructor;
      let n = 0;
      for (const p of m.touchable) {
        const f = p.fixture;
        if (!f.control || f.chain) continue;
        n++;
        kinds.add(f.control);
        const h = p.heart.clone().applyMatrix4(p.inner.matrix).applyMatrix4(p.mount.matrix);
        const room = f.at[0] > plan.lock[1] ? [plan.lock[1] + 0.3, 1.75] : f.at[0] > plan.lock[0] ? [plan.lock[0] + 0.3, plan.lock[1] - 0.3] : [-4.2, plan.lock[0] - 0.3];
        const x = Math.max(room[0], Math.min(room[1], h.x < room[0] + 0.1 ? h.x + 0.7 : h.x > 2 ? 1.75 : h.x));
        c.sit(-1);
        v.stand(x, Math.abs(h.z) < 0.1 ? 0.0 : -Math.sign(h.z) * 0.1);
        c.walk(0, { thrust: 0, strafe: 0, yaw: 0 });
        const d = h.clone().sub(c.at);
        c.face(Math.atan2(-d.z, d.x), Math.atan2(d.y, Math.hypot(d.x, d.z)));
        c.look(cam);
        const got = c.find(cam, 0, 0);
        if (got?.fixture.control !== f.control) { miss.push(f.kind + ":" + f.control + ">" + (got?.fixture.control ?? got?.fixture.kind)); continue; }
        const was = c.settings[f.control];
        let said = "";
        const keep = c.notes.notice;
        c.notes.notice = (t) => (said = t);
        if (f.lever) { c.press(got); c.pull(0, -40); c.release(); } else c.tap(got);
        c.notes.notice = keep;
        if (c.settings[f.control] === was && !said) dead.push(f.control);
        if (f.lever) c.command(f.control, 0); else if (c.settings[f.control] !== was) c.command(f.control, was);
      }
      c.sit(0);
      return { n, kinds: kinds.size, miss, dead };
    })()`);
    return {
      ok: !r.miss.length && !r.dead.length && r.kinds === 27,
      text: `ชิ้นที่กดได้ ${r.n} ครบ ${r.kinds} จาก 27 ช่อง ชี้พลาด ${r.miss.join(" ") || 0} กดไม่ติด ${r.dead.join(" ") || 0}`,
    };
  },
  // กดปุ่มบนแผงด้วยเมาส์จริงจากที่นั่งคนขับ
  click: async ({ run, mouse, sleep, shot }) => {
    await run(`(() => { ${inside} c.sit(0); c.face(-0.3, -0.42); })()`);
    await sleep(500);
    const at =
      await run(`(() => { const m = __dive.made.model; const p = m.touchable.find((p) => p.fixture.kind.startsWith("Button_") && p.fixture.control === "Sonar");
      const q = p.heart.clone().applyMatrix4(p.inner.matrixWorld).project(__dive.camera); return [(q.x + 1) / 2 * innerWidth, (1 - q.y) / 2 * innerHeight]; })()`);
    const read = "__dive.captain.settings.Sonar";
    const a = await run(read);
    await mouse("mouseMoved", at[0], at[1], { button: "none", buttons: 0 });
    await sleep(200);
    const tip = await run(
      `[...document.querySelectorAll("p")].map((p) => p.textContent).find((t) => t.startsWith("โซนาร์")) ?? ""`,
    );
    await shot("ship-hover");
    await mouse("mousePressed", at[0], at[1], { clickCount: 1 });
    await mouse("mouseReleased", at[0], at[1], { clickCount: 1, buttons: 0 });
    await sleep(300);
    const b = await run(read);
    await run("__dive.captain.command('Sonar', 1)");
    return { ok: a === 1 && b === 0 && tip !== "", text: `โซนาร์ ${a} เป็น ${b} ป้าย ${tip}` };
  },
  // คันเร่งค้างไว้แล้วยานแล่นเอง หน้าปัดความเร็วกับรอบเครื่องตาม
  throttle: async ({ run, sleep }) => {
    await run(`(() => { ${inside} __dive.place(); c.command("Throttle", 1); })()`);
    for (let i = 0; i < 30 && (await run("__dive.captain.readings.speed")) < 7.2; i++) await sleep(300);
    const r = await run(
      `(() => { const c = __dive.captain; const r = { ...c.readings, needle: __dive.made.model.parts.find((p) => p.fixture.dial === __dive.made.plan.dials.findIndex((d) => d.gauge === "speed")).inner.rotation.y }; c.command("Throttle", 0); return r; })()`,
    );
    return {
      ok: r.speed > 7 && r.rpm > 1000 && r.needle < 1.9,
      text: `ความเร็ว ${r.speed.toFixed(1)} m/s รอบ ${r.rpm.toFixed(0)} เข็ม ${r.needle.toFixed(2)}`,
    };
  },
  // เดินจากห้องคนขับไปห้องเครื่อง ประตูปิดต้องหยุด เปิดแล้วต้องผ่าน
  walk: async ({ run, key, sleep }) => {
    await run(
      `(() => { ${inside} __dive.place(); c.sit(-1); v.stand(1.5, 0); c.command("InnerDoor", 0); c.command("EngineDoor", 0); })()`,
    );
    await sleep(1500);
    const x = "__dive.captain.where.x";
    await key("KeyW", 2600);
    const shut = await run(x);
    await run(`__dive.captain.command("InnerDoor", 1); __dive.captain.command("EngineDoor", 1)`);
    await sleep(1800);
    await key("KeyW", 3800);
    const far = await run(x);
    await run(`__dive.captain.command("InnerDoor", 0); __dive.captain.command("EngineDoor", 0); __dive.captain.sit(0)`);
    return {
      ok: shut > -0.5 && shut < 0 && far < -4,
      text: `ประตูปิดหยุดที่ ${shut.toFixed(2)} เปิดแล้วถึง ${far.toFixed(2)}`,
    };
  },
  // ลำดับออกน้ำ เปิดประตูนอกก่อนไม่ได้ เติมน้ำแล้วจึงเปิดได้
  airlock: async ({ run, sleep, shot }) => {
    await run(
      `(() => { ${inside} __dive.place(); c.suit = -1; c.sit(-1); v.stand(-1.83, 0.2); c.face(Math.PI / 2, -0.1); })()`,
    );
    await run('__dive.captain.command("InnerDoor", 0)');
    for (let i = 0; i < 40 && (await run("__dive.captain.readings.inner_door")) > 0.005; i++) await sleep(200);
    const first = await run(`__dive.captain.command("OuterDoor", 1)`);
    const bare = await run(`__dive.captain.command("Equalize", 1)`);
    await run(`__dive.captain.wear(0)`);
    await sleep(300);
    const fill = await run(`__dive.captain.command("Equalize", 1)`);
    await sleep(5000);
    await run("document.querySelector('.visor')?.style.setProperty('opacity', '0')");
    await shot("ship-flood");
    for (let i = 0; i < 40 && (await run("__dive.captain.readings.lock_water")) < 100; i++) await sleep(500);
    await sleep(2500);
    const open = await run(`__dive.captain.command("OuterDoor", 1)`);
    await sleep(2500);
    await shot("ship-outer-open");
    const door = await run("__dive.captain.readings.outer_door");
    await run(`__dive.captain.command("OuterDoor", 0)`);
    await sleep(2500);
    const drain = await run(`__dive.captain.command("Equalize", 0)`);
    return {
      ok: !first && !bare && fill && open && door > 0.9 && drain,
      text: `ก่อนปรับ ${first} ไม่สวมชุด ${bare} สวมแล้ว ${fill} เปิด ${open} บานเปิด ${door.toFixed(2)} ระบาย ${drain}`,
    };
  },
  panel: async ({ run, sleep, shot }) => {
    await run(
      `(() => { ${inside} __dive.place(); [...document.querySelectorAll("button")].find((b) => b.textContent.includes("แผงควบคุม"))?.click(); })()`,
    );
    await sleep(900);
    const n = await run(`document.querySelectorAll('aside [role=switch], aside input[type=range]').length`);
    const a = await run("__dive.captain.settings.CabinLight");
    await run(
      `[...document.querySelectorAll("aside [role=switch]")].find((b) => b.textContent.startsWith("ไฟในห้อง")).click()`,
    );
    await sleep(400);
    const b = await run("__dive.captain.settings.CabinLight");
    await shot("ship-panel");
    await run(
      `[...document.querySelectorAll("button")].find((b) => b.textContent.includes("ปิดแผง")).click(); __dive.captain.command("CabinLight", 1)`,
    );
    return { ok: n === 27 && a !== b, text: `${n} ช่องในรายการ ไฟห้อง ${a} เป็น ${b}` };
  },
  shipNight: night(true),
  nightSeat: sit("ship-night-seat", 0, 0, -0.16),
  nightAisle: stand("ship-night-aisle", -0.35, 0, 0, -0.16),
  nightDark: stand(
    "ship-night-off",
    -0.35,
    0,
    0,
    -0.16,
    'c.command("CabinLight", 0); c.command("RedLight", 1); setTimeout(() => { c.command("CabinLight", 1); c.command("RedLight", 0); }, 4500);',
  ),
  nightLock: stand("ship-night-lock", -1.2, 0, Math.PI - 0.35, -0.12),
  shipDay: night(false),
};
