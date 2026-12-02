// tool/dispdbg/bsp-entities.mjs —— 列出 BSP 实体表里的 classname 统计，便于确认天气实体进没进去
// 用法: node tool/dispdbg/bsp-entities.mjs <x.bsp> [关键字...]
import fs from "node:fs";

const [file, ...keys] = process.argv.slice(2);
const b = fs.readFileSync(file);
const base = b.readInt32LE(8) <= 1 ? 12 : 8;   // v20+ 有 mapRevision
const off = b.readInt32LE(base + 0), len = b.readInt32LE(base + 4);
const text = b.toString("utf8", off, off + len);

const counts = new Map();
for (const m of text.matchAll(/"classname"\s+"([^"]+)"/g)) {
  counts.set(m[1], (counts.get(m[1]) || 0) + 1);
}
console.log(`${file}\n实体类共 ${counts.size} 种，总 ${[...counts.values()].reduce((a, b2) => a + b2, 0)} 个`);
for (const k of keys.length ? keys : [...counts.keys()].sort()) {
  const n = counts.get(k) || 0;
  console.log(`  ${k.padEnd(26)} ${n}`);
}
// 顺带打印降水实体的键值，确认 preciptype 等被保留
const precip = text.match(/"classname"\s+"func_precipitation"[\s\S]{0,500}?\n\}/);
if (precip) console.log("\n--- func_precipitation ---\n" + precip[0]);
