#!/usr/bin/env node
// ราวกั้น Rust ส่วนที่คอมไพเลอร์กันเองไม่ได้ (ยกแบบจากชั้นหนัง สกิล rust-guardrails ข้อ 5)
//   ① ใครถอดหรือลดระดับราวกั้นใน Cargo.toml clippy.toml
//   ② โค้ดจริงมี unwrap expect unsafe หรือป้าย allow · โปรเจกต์นี้เริ่มใหม่ ทุกไฟล์สะอาด จึงไม่มีรายการฐาน เจอเมื่อไหร่แดงเมื่อนั้น
// ใช้: node scripts/check-rust-guard.mjs
import { readFileSync, readdirSync } from "node:fs";
import { dirname, join, relative } from "node:path";
import { fileURLToPath } from "node:url";

const RUST = join(dirname(fileURLToPath(import.meta.url)), "..", "rust");
const read = (f) => readFileSync(f, "utf8").replaceAll("\r\n", "\n");
const walk = (d) =>
  readdirSync(d, { withFileTypes: true }).flatMap((e) =>
    e.isDirectory() ? walk(join(d, e.name)) : e.name.endsWith(".rs") ? [join(d, e.name)] : [],
  );
const bad = [];

for (const crate of ["core", "wasm"]) {
  const t = read(join(RUST, crate, "Cargo.toml"));
  const block = (name) => new RegExp(`\\[lints\\.${name}\\]([\\s\\S]*?)(\\n\\[|$)`).exec(t)?.[1] ?? "";
  // cell-core ต้องไม่มี unsafe เลย ป้ายยกเว้นก็ใช้ไม่ได้
  const level = crate === "core" ? "forbid" : "(deny|forbid)";
  if (!new RegExp(`^unsafe_code\\s*=\\s*"${level}"`, "m").test(block("rust"))) bad.push(`${crate}/Cargo.toml unsafe_code ถูกลดระดับ`);
  for (const k of ["unwrap_used", "expect_used", "panic", "todo", "unimplemented"])
    if (!new RegExp(`^${k}\\s*=\\s*"(deny|forbid)"`, "m").test(block("clippy"))) bad.push(`${crate}/Cargo.toml ${k} ถูกลดระดับ`);
}
for (const k of ["allow-unwrap-in-tests", "allow-expect-in-tests"])
  if (!new RegExp(`^${k}\\s*=\\s*true`, "m").test(read(join(RUST, "clippy.toml")))) bad.push(`clippy.toml ${k} หายไป`);

const RULES = [
  [/\.unwrap\(\)/g, ".unwrap()"],
  [/\.expect\(/g, ".expect("],
  [/\bunsafe\b/g, "unsafe"],
  [/#!?\[(allow|expect)\(/g, "ป้ายยกเว้น"],
  [/\b(panic|todo|unimplemented|unreachable)!/g, "คำสั่งที่ทำให้โปรแกรมล้มเอง"],
];
const files = ["core/src", "wasm/src"].flatMap((d) => walk(join(RUST, d)));
for (const f of files) {
  // ตัดข้อความกับคอมเมนต์ก่อนนับ
  const t = read(f).replace(/"(?:[^"\\]|\\.)*"/g, '""').replace(/\/\/[^\n]*/g, "");
  for (const [re, name] of RULES) {
    const n = (t.match(re) ?? []).length;
    if (n) bad.push(`${relative(RUST, f).replaceAll("\\", "/")} ${name} ${n} จุด`);
  }
}
if (bad.length) {
  for (const b of bad) console.log(b);
  console.log(`ราวกั้นไม่ผ่าน ${bad.length} ข้อ แก้โค้ด ห้ามแก้ราวกั้น`);
  process.exit(1);
}
console.log(`ราวกั้นผ่าน ${files.length} ไฟล์`);
