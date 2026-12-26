#!/usr/bin/env node
// สร้างไฟล์ WebAssembly จาก rust/ ลง src/wasm/pkg
// ใช้: node scripts/build-wasm.mjs
// คอมไพล์ทีละงาน ความสำคัญต่ำ เพราะเครื่องแรม 8 GB
import { execFileSync } from "node:child_process";
import { existsSync, readFileSync } from "node:fs";
import { constants, setPriority } from "node:os";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

const ROOT = join(dirname(fileURLToPath(import.meta.url)), "..");
const RUST = join(ROOT, "rust");
const PKG = join(ROOT, "src", "wasm", "pkg");
const TARGET = "wasm32-unknown-unknown";

// ที่อยู่โปรเจกต์ยาวเกินที่ตัวลิงก์ของวินโดวส์รับได้ จึงคอมไพล์ในที่อยู่สั้นบนไดรฟ์ D
if (!process.env.CARGO_TARGET_DIR && existsSync("D:/dev")) process.env.CARGO_TARGET_DIR = "D:/dev/tmp/cell-world-target";

setPriority(constants.priority.PRIORITY_LOW);
const run = (cmd, args) =>
  execFileSync(cmd, args, { cwd: ROOT, encoding: "utf8", stdio: ["ignore", "pipe", "inherit"], windowsHide: true });

const need = /^wasm-bindgen = "=([\d.]+)"/m.exec(readFileSync(join(RUST, "wasm", "Cargo.toml"), "utf8"))?.[1];
const have = run("wasm-bindgen", ["--version"]).trim().split(" ").at(-1);
if (need !== have) throw new Error(`wasm-bindgen ในเครื่องรุ่น ${have} ต้องเป็น ${need}`);

run("cargo", [
  "build",
  "--manifest-path",
  "rust/Cargo.toml",
  "-p",
  "cell-wasm",
  "--release",
  "--target",
  TARGET,
  "-j",
  "1",
]);
run("wasm-bindgen", [
  join(process.env.CARGO_TARGET_DIR ?? join(RUST, "target"), TARGET, "release", "cell_wasm.wasm"),
  "--target",
  "web",
  "--out-dir",
  PKG,
]);
console.log(`สร้างแล้ว ${readFileSync(join(PKG, "cell_wasm_bg.wasm")).length.toLocaleString("en-US")} ไบต์`);
