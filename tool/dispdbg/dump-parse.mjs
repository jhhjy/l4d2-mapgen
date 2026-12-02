// 解析 Windows minidump（.mdmp）：异常地址、模块表、线程上下文、内存里的代码指针
// 用法: node tool/dispdbg/dump-parse.mjs <dump.mdmp>
import fs from "node:fs";

const file = process.argv[2];
if (!file) { console.error("usage: node dump-parse.mjs <dump.mdmp>"); process.exit(1); }
const b = fs.readFileSync(file);
const u32 = (o) => b.readUInt32LE(o);
const u64 = (o) => Number(b.readBigUInt64LE(o));
const cstr = (o) => { let e = o; while (e < b.length && b[e] !== 0) e++; return b.toString("utf8", o, e); };

if (b.toString("ascii", 0, 4) !== "MDMP") { console.error("not a minidump"); process.exit(1); }
const nStreams = u32(8);
const dirRva = u32(12);
const out = { file, size: b.length, nStreams, streams: {}, exception: null, modules: [], threads: [], memRanges: [], codeWords: [] };

for (let i = 0; i < nStreams; i++) {
  const e = dirRva + i * 12;
  const type = u32(e), size = u32(e + 4), rva = u32(e + 8);
  out.streams[type] = { size, rva };
  if (type === 6) { // ExceptionStream
    const code = u32(rva + 8), flags = u32(rva + 12);
    const rec = u64(rva + 16), addr = u64(rva + 24);
    const np = u32(rva + 32);
    const info = [];
    for (let k = 0; k < 15; k++) info.push(u64(rva + 40 + k * 8));
    out.exception = { threadId: u32(rva), code: "0x" + code.toString(16).padStart(8, "0"), flags: "0x" + flags.toString(16),
      address: "0x" + addr.toString(16).padStart(8, "0"), addrNum: addr, paramCount: np, info: info.slice(0, np).map(v => "0x" + v.toString(16)) };
  } else if (type === 4) { // ModuleList
    const n = u32(rva);
    for (let k = 0; k < n; k++) {
      const m = rva + 4 + k * 108;
      const base = u64(m), sz = u32(m + 8), ts = u32(m + 12), namerva = u32(m + 20);
      const len = u32(namerva);
      out.modules.push({ base: "0x" + base.toString(16), baseNum: base, size: sz, timestamp: ts,
        name: b.toString("utf16le", namerva + 4, namerva + 4 + len) });
    }
  } else if (type === 3) { // ThreadList
    const n = u32(rva);
    for (let k = 0; k < n; k++) {
      const t = rva + 4 + k * 48;
      out.threads.push({ id: u32(t), suspend: u32(t + 4), priorityClass: u32(t + 8), priority: u32(t + 12),
        teb: u64(t + 16), stackStart: u64(t + 24), stackSize: u32(t + 32), stackRva: u32(t + 36), ctxSize: u32(t + 40), ctxRva: u32(t + 44) });
    }
  } else if (type === 5) { // MemoryList
    const n = u32(rva);
    for (let k = 0; k < n; k++) {
      const m = rva + 4 + k * 16;
      out.memRanges.push({ start: u64(m), size: u32(m + 8), rva: u32(m + 12) });
    }
  }
}

// 扫描所有内存页，收集落在 vbsp 代码段内的 dword（疑似返回地址/函数指针）
const img = out.modules.find(m => /vbsp\.exe$/i.test(m.name)) || out.modules[0];
const lo = img ? img.baseNum : 0x400000;
const hi = lo + (img ? img.size : 0x200000);
const hits = new Map();
for (const r of out.memRanges) {
  for (let o = r.rva; o + 4 <= r.rva + r.size; o += 4) {
    const v = u32(o);
    if (v >= lo && v < hi) {
      const key = "0x" + v.toString(16);
      if (!hits.has(key)) hits.set(key, 0);
      hits.set(key, hits.get(key) + 1);
    }
  }
}
out.codeWords = [...hits.entries()].sort((a, b2) => b2[1] - a[1]).slice(0, 200)
  .map(([addr, count]) => ({ addr, rva: "0x" + (parseInt(addr, 16) - lo).toString(16), count }));

out.image = img ? { name: img.name, base: img.base, size: img.size } : null;
console.log(JSON.stringify(out, null, 1));
