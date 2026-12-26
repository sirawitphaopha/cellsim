#!/usr/bin/env node
// ปั้นโมเดลใน Blender แบบเบื้องหลัง ไม่เปิดหน้าต่าง
// ใช้: node scripts/blender.mjs mito surface structure
// เครื่องแรม 8 GB เคยค้างเพราะ Blender แรมว่างต่ำกว่าเกณฑ์สองรอบติดกัน หยุดตัวที่เปิดเองทันที
import { spawn } from "node:child_process";
import { existsSync, readdirSync } from "node:fs";
import { constants, freemem, setPriority } from "node:os";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

const ROOT = join(dirname(fileURLToPath(import.meta.url)), "..");
const HOME = "C:/Program Files/Blender Foundation";
const FLOOR = 350;
const free = () => Math.round(freemem() / 1048576);
const exe =
  process.env.BLENDER ??
  readdirSync(HOME)
    .sort()
    .reverse()
    .map((d) => join(HOME, d, "blender.exe"))
    .find((f) => existsSync(f));
if (!exe) throw new Error("ไม่พบ Blender ในเครื่อง");
setPriority(constants.priority.PRIORITY_LOW);

function run(name) {
  return new Promise((done) => {
    const file = join(ROOT, "blender", `build_${name}.py`);
    const child = spawn(exe, ["--background", "--factory-startup", "--python-exit-code", "1", "--python", file], {
      windowsHide: true,
      env: {
        ...process.env,
        PYTHONIOENCODING: "utf-8",
        PYTHONUTF8: "1",
        PYTHONUNBUFFERED: "1",
      },
    });
    setPriority(child.pid, constants.priority.PRIORITY_LOW);
    let low = 0;
    let least = free();
    const watch = setInterval(() => {
      const now = free();
      least = Math.min(least, now);
      low = now < FLOOR ? low + 1 : 0;
      if (low >= 2) {
        console.log(`หยุดเอง แรมว่างเหลือ ${now} MB`);
        child.kill();
      }
    }, 1500);
    const show = (d) => {
      for (const l of d.toString("utf8").split(/\r?\n/))
        if (/ส่งออก|Error|Traceback|File "|line \d+/.test(l)) console.log(l.slice(0, 220));
    };
    child.stdout.on("data", show);
    child.stderr.on("data", show);
    child.on("exit", (code) => {
      clearInterval(watch);
      console.log(`แรมว่างต่ำสุด ${least} MB`);
      done(code ?? 1);
    });
  });
}

for (const name of process.argv.slice(2)) {
  const code = await run(name);
  if (code) process.exit(code);
}
