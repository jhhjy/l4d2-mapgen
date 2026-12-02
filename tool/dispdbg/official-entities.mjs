// tool/dispdbg/official-entities.mjs —— 看官图实体表里都有什么
// 用法: node tool/dispdbg/official-entities.mjs [map] [classname...]
import fs from "node:fs";
import { join } from "node:path";

const MAPDIR = "D:/SteamLibrary/steamapps/common/Left 4 Dead 2/left4dead2/maps";
const [map = "c1m1_hotel", ...want] = process.argv.slice(2);
const buf = fs.readFileSync(join(MAPDIR, map + ".bsp"));
const base = buf.readInt32LE(8) <= 1 ? 12 : 8;
const off = buf.readInt32LE(base), len = buf.readInt32LE(base + 4);
const text = buf.toString("utf8", off, off + len);

const counts = new Map();
for (const m of text.matchAll(/"classname"\s+"([^"]+)"/g)) counts.set(m[1], (counts.get(m[1]) || 0) + 1);
console.log(`== ${map} 实体种类 ${counts.size} ==`);
console.log([...counts.entries()].sort((a, b) => b[1] - a[1]).slice(0, 30).map(([k, v]) => `${k}×${v}`).join("\n"));

// 打印指定类名的头两个实例
for (const cls of want) {
  let n = 0;
  const re = new RegExp(`\\{[^{}]*"classname"\\s+"${cls}"[^{}]*\\}`, "g");
  for (const m of text.matchAll(re)) {
    console.log(`\n--- ${cls} #${++n} ---`);
    console.log(m[0].trim());
    if (n >= 2) break;
  }
}
