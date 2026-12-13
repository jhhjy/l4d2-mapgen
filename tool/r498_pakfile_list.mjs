// tool\r498_pakfile_list.mjs —— 列出 BSP 内嵌 PAKFILE（lump 40）里的条目
//
// 为什么需要它：r498_bsp_lumpdiff 证明 nav_generate 只改了 lump 40 PAKFILE（265,273 → 1,757,064 B，
// 占全部体积差 1,491,788 B 的 99.998%）。要判断「这 1.49 MB 是什么、能不能消掉」，
// 必须把内嵌 pak 的目录树读出来。
//
// 格式（Source 内嵌 pak，与 VPK v1 目录区同构）：
//   树节点 = 以 0 结尾的路径段；读完路径段后跟一个 entry 结构：
//     uint32 crc | uint16 preloadBytes | uint16 archiveIndex | uint32 entryOffset | uint32 entryLength | uint16 terminator(0xFFFF)
//   terminator == 0xFFFF 表示这是目录（其后紧跟子节点），否则是文件（其后紧跟下一节点）。
//
// 用法：node tool/r498_pakfile_list.mjs --bsp <file.bsp> [--top 40]

import { readFileSync } from "node:fs";

const args = process.argv.slice(2);
const arg = (k, d) => { const i = args.indexOf(k); return i >= 0 ? args[i + 1] : d; };
const BSP = arg("--bsp", ""), TOP = Number(arg("--top", "40"));
if (!BSP) { console.error("用法: --bsp <file.bsp> [--top N]"); process.exit(2); }

const buf = readFileSync(BSP);
const lumps = [];
for (let i = 0; i < 64; i++) {
  const base = 8 + i * 16;
  lumps.push({ version: buf.readInt32LE(base), offset: buf.readInt32LE(base + 4), len: buf.readInt32LE(base + 8) });
}
const pak = lumps[40];
console.log(`BSP = ${BSP} (${buf.length} B)`);
console.log(`PAKFILE lump40: offset=${pak.offset} len=${pak.len}`);
if (!pak.len) { console.log("无内嵌 pakfile。"); process.exit(0); }

const start = pak.offset, end = pak.offset + pak.len;
let p = start;
const files = [];
let guard = 0;

function readCStr() {
  let s = "";
  while (p < end && buf[p] !== 0) { s += String.fromCharCode(buf[p]); p++; }
  p++; // 跳过结尾 0
  return s;
}

// 递归读目录树
function readDir(prefix, depth) {
  while (p < end && guard++ < 200000) {
    const name = readCStr();
    if (p + 18 > end) return;
    const crc = buf.readUInt32LE(p);
    const preload = buf.readUInt16LE(p + 4);
    const archiveIndex = buf.readUInt16LE(p + 6);
    const entryOffset = buf.readUInt32LE(p + 8);
    const entryLength = buf.readUInt32LE(p + 12);
    const term = buf.readUInt16LE(p + 16);
    p += 18;
    const full = prefix ? prefix + "/" + name : name;
    if (term === 0xffff) {
      // 目录：继续读子节点；空名 + 0xffff 表示本级结束
      if (name === "" ) return;
      readDir(full, depth + 1);
    } else {
      files.push({ path: full, crc, preload, archiveIndex, entryOffset, entryLength });
    }
  }
}
readDir("", 0);

console.log(`条目数 = ${files.length}`);
let total = 0;
for (const f of files) total += f.entryLength;
console.log(`条目总字节 = ${total}`);
console.log("");
console.log("按目录聚合：");
const byDir = new Map();
for (const f of files) {
  const d = f.path.includes("/") ? f.path.slice(0, f.path.lastIndexOf("/")) : "(根)";
  const cur = byDir.get(d) || { n: 0, bytes: 0 };
  cur.n++; cur.bytes += f.entryLength;
  byDir.set(d, cur);
}
[...byDir.entries()].sort((a, b) => b[1].bytes - a[1].bytes).slice(0, 25)
  .forEach(([d, v]) => console.log(`  ${String(v.n).padStart(3)} 个  ${String(v.bytes).padStart(9)} B  ${d}`));

console.log("");
console.log(`最大的 ${TOP} 个文件：`);
files.sort((a, b) => b.entryLength - a.entryLength).slice(0, TOP)
  .forEach((f) => console.log(`  ${String(f.entryLength).padStart(9)} B  ${f.path}`));
