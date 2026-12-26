#!/usr/bin/env node
// ตรวจหน้าขับยานด้วยเบราว์เซอร์เบื้องหลัง ไม่มีหน้าต่างขึ้นจอ
// ใช้: node scripts/look-dive.mjs [ชื่อข้อ ...]   ต้องเปิดเซิร์ฟเวอร์ทดสอบพอร์ต 4100 ไว้ก่อน
import { spawn } from "node:child_process";
import { existsSync, mkdirSync, mkdtempSync, rmSync, writeFileSync } from "node:fs";
import { freemem, tmpdir } from "node:os";
import { join } from "node:path";

// ใช้: node scripts/look-dive.mjs parts [ชื่อข้อ ...]   ตรวจหน้าแยกชิ้นแทน
const PARTS = process.argv[2] === "parts";
const { STEPS } = await import(PARTS ? "./look-parts-steps.mjs" : "./look-dive-steps.mjs");
const PAGE = PARTS ? "parts.html" : "dive.html";
const READY = PARTS ? "!!window.__bench && !!document.querySelector('input[type=range]')" : "!!window.__dive";

const EXE = [
  "C:/Program Files/Google/Chrome/Application/chrome.exe",
  "C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe",
].find((f) => existsSync(f));
if (!EXE) throw new Error("ไม่พบเบราว์เซอร์");
if (freemem() < 600 * 1048576) throw new Error(`แรมว่างเหลือ ${Math.round(freemem() / 1048576)} MB ไม่เปิดเบราว์เซอร์`);

const profile = mkdtempSync(join(tmpdir(), "look-dive-"));
const child = spawn(
  EXE,
  [
    "--headless=new",
    "--remote-debugging-port=0",
    `--user-data-dir=${profile}`,
    "--window-size=1280,720",
    "--no-first-run",
    "--mute-audio",
    "--use-angle=d3d11",
    "about:blank",
  ],
  { windowsHide: true, stdio: ["ignore", "ignore", "pipe"] },
);
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
// เปิดค้างเกินสองนาทีปิดเอง
const kill = setTimeout(() => child.kill(), 120_000);

const url = await new Promise((done, fail) => {
  let text = "";
  child.stderr.on("data", (d) => {
    text += d;
    const m = /ws:\/\/[^\s]+/.exec(text);
    if (m) done(m[0]);
  });
  child.on("exit", () => fail(new Error("เบราว์เซอร์ปิดไปก่อน " + text.slice(-300))));
});
const port = new URL(url).port;
const page = (await (await fetch(`http://127.0.0.1:${port}/json`)).json()).find((t) => t.type === "page");
const ws = new WebSocket(page.webSocketDebuggerUrl);
await new Promise((r) => ws.addEventListener("open", r));
let id = 0;
const waiting = new Map();
const errors = [];
const blank = [];
ws.addEventListener("message", (e) => {
  const m = JSON.parse(e.data);
  if (m.id) {
    waiting.get(m.id)?.(m);
    waiting.delete(m.id);
  } else if (m.method === "Runtime.exceptionThrown")
    errors.push(m.params.exceptionDetails.exception?.description ?? m.params.exceptionDetails.text);
  else if (m.method === "Runtime.consoleAPICalled" && ["error", "warning"].includes(m.params.type))
    errors.push(m.params.args.map((a) => a.description ?? a.value).join(" "));
});
const send = (method, params = {}) =>
  new Promise((r) => {
    waiting.set(++id, r);
    ws.send(JSON.stringify({ id, method, params }));
  });
const run = async (expression) => {
  const r = await send("Runtime.evaluate", {
    expression,
    awaitPromise: true,
    returnByValue: true,
  });
  if (r.result.exceptionDetails) throw new Error(r.result.exceptionDetails.exception?.description ?? "รันในหน้าไม่ได้");
  return r.result.result.value;
};
const key = async (code, ms) => {
  const k = code.startsWith("Key") ? code[3].toLowerCase() : code === "Space" ? " " : code;
  await send("Input.dispatchKeyEvent", { type: "keyDown", code, key: k });
  await sleep(ms);
  await send("Input.dispatchKeyEvent", { type: "keyUp", code, key: k });
};
const shot = async (name) => {
  const r = await send("Page.captureScreenshot", { format: "png" });
  mkdirSync(".shots", { recursive: true });
  const png = Buffer.from(r.result.data, "base64");
  writeFileSync(`.shots/${PARTS ? "parts" : "dive"}-${name}.png`, png);
  // จอว่างบีบได้เล็กมาก ภาพฉากจริงใหญ่กว่านี้หลายเท่า
  if (png.length < (PARTS || name.startsWith("night") ? 40_000 : 150_000)) blank.push(name);
};
const mouse = (type, x, y, more = {}) =>
  send("Input.dispatchMouseEvent", {
    type,
    x,
    y,
    button: "left",
    buttons: 1,
    ...more,
  });
const size = (width, height, mobile = false) =>
  send("Emulation.setDeviceMetricsOverride", {
    width,
    height,
    deviceScaleFactor: 1,
    mobile,
  });

let failed = 0;
try {
  await send("Runtime.enable");
  await send("Page.enable");
  await size(1280, 720);
  await send("Page.navigate", { url: "http://127.0.0.1:4100/" + PAGE + "" });
  for (let i = 0; i < 200 && !(await run(READY)); i++) await sleep(200);
  if (!(await run(READY))) throw new Error("หน้าไม่พร้อมใน 40 วินาที " + errors.join(" | "));
  await sleep(1500);
  const pick = process.argv.slice(PARTS ? 3 : 2);
  for (const [name, step] of Object.entries(STEPS)) {
    if (pick.length && !pick.includes(name)) continue;
    const note = await step({ run, key, shot, mouse, size, sleep, send });
    const ok = note?.ok ?? true;
    if (!ok) failed++;
    console.log(`${ok ? "ผ่าน" : "ตก"} ${name} ${note?.text ?? ""}`);
  }
} catch (e) {
  failed++;
  console.log("ตก", e.message);
}
console.log(
  errors.length
    ? `ข้อผิดพลาดในหน้า ${errors.length}\n${[...new Set(errors)].join("\n").slice(0, 1500)}`
    : "ไม่มีข้อผิดพลาดในหน้า",
);
if (blank.length) {
  failed++;
  console.log(`ตก จอว่าง ${blank.join(" ")}`);
}
clearTimeout(kill);
await send("Browser.close").catch(() => {});
await sleep(800);
child.kill();
rmSync(profile, {
  recursive: true,
  force: true,
  maxRetries: 5,
  retryDelay: 300,
});
process.exit(failed || errors.length ? 1 : 0);
