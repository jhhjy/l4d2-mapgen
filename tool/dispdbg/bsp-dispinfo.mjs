// tool/dispdbg/bsp-dispinfo.mjs —— 读 BSP 的 dispinfo lump，确认位移面真的进了 BSP。
// 用法: node tool/dispdbg/bsp-dispinfo.mjs <x.bsp> [...]
import fs from "node:fs";

const LUMP_DISPINFO = 26;
const DISPINFO_SIZE = 176; // ddispinfo_t

for (const p of process.argv.slice(2)) {
  if (!fs.existsSync(p)) { console.log(`${p}: 不存在`); continue; }
  const b = fs.readFileSync(p);
  const magic = b.toString("latin1", 0, 4);
  const version = b.readInt32LE(4);
  // VBSP v20+ 在版本号后多一个 mapRevision，lump 表从 12 开始
  const lumpBase = b.readInt32LE(8) <= 1 ? 12 : 8;
  const off = lumpBase + LUMP_DISPINFO * 16;
  const lumpOff = b.readInt32LE(off);
  const lumpLen = b.readInt32LE(off + 4);
  const count = lumpLen / DISPINFO_SIZE;
  console.log(`${p}\n  magic=${magic} version=${version} dispinfo offset=${lumpOff} len=${lumpLen} count=${count}`);
  if (count > 0) {
    // 取第一条：startPosition(0..11) dispVertStart(12) dispTriStart(16) power(20==u16) minTess(22) ...
    let startZ = 0, endZ = 0;
    for (let i = 0; i < Math.min(count, 3); i++) {
      const o = lumpOff + i * DISPINFO_SIZE;
      const sx = b.readFloatLE(o), sy = b.readFloatLE(o + 4), sz = b.readFloatLE(o + 8);
      const power = b.readUInt16LE(o + 20);
      console.log(`  #${i} start=(${sx},${sy},${sz}) power=${power} vertStart=${b.readInt32LE(o + 12)}`);
      startZ = sz;
      endZ = sz;
    }
  }
}
