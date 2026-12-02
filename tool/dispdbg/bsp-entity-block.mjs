// tool/dispdbg/bsp-entity-block.mjs —— 打印 BSP 实体表里某个 classname 的完整键值
// 用法: node tool/dispdbg/bsp-entity-block.mjs <x.bsp> <classname>
import fs from "node:fs";

const [file, cls] = process.argv.slice(2);
const b = fs.readFileSync(file);
const base = b.readInt32LE(8) <= 1 ? 12 : 8;
const off = b.readInt32LE(base), len = b.readInt32LE(base + 4);
const text = b.toString("utf8", off, off + len);

const models = text.match(/"model" "\*\d+"/g) || [];
console.log(`brush model 数量: ${models.length}`);

const i = text.indexOf(`"classname" "${cls}"`);
if (i < 0) { console.log(`实体表里没有 ${cls}`); process.exit(0); }
// 向前找到该实体块的起始 {
let s = text.lastIndexOf("\n{", i);
if (s < 0) s = text.lastIndexOf("{", i);
console.log(`--- ${cls} ---`);
console.log(text.slice(Math.max(0, s), i + 400));
