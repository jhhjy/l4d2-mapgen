// 从 minidump 提取：异常线程 x86 上下文寄存器、栈回溯（EBP 链 + 栈上代码指针）
// 用法: node tool/dispdbg/dump-ctx.mjs <dump.mdmp>
import fs from "node:fs";

const file = process.argv[2];
const b = fs.readFileSync(file);
const u32 = (o) => b.readUInt32LE(o);
const u64 = (o) => Number(b.readBigUInt64LE(o));

const nStreams = u32(8), dirRva = u32(12);
const streams = {};
for (let i = 0; i < nStreams; i++) {
  const e = dirRva + i * 12;
  streams[u32(e)] = { size: u32(e + 4), rva: u32(e + 8) };
}

// 模块表
const mod = streams[4];
const nMod = u32(mod.rva);
const modules = [];
for (let k = 0; k < nMod; k++) {
  const m = mod.rva + 4 + k * 108;
  const base = u64(m), sz = u32(m + 8), nr = u32(m + 20);
  const len = u32(nr);
  modules.push({ base, size: sz, name: b.toString("utf16le", nr + 4, nr + 4 + len) });
}
const img = modules.find(m => /vbsp\.exe$/i.test(m.name));
const IMG = img.base;
const norm = (va) => "0x" + (va - IMG + 0x400000).toString(16); // 归一化到默认镜像基址 0x400000

// 异常
const ex = streams[6];
const threadId = u32(ex.rva);
const code = u32(ex.rva + 8);
const addr = u64(ex.rva + 24);
const np = u32(ex.rva + 32);
const info = [...Array(np)].map((_, k) => u64(ex.rva + 40 + k * 8));
const ctxDescSize = u32(ex.rva + 160), ctxDescRva = u32(ex.rva + 164);

// 线程表 + 上下文
const th = streams[3];
const nTh = u32(th.rva);
let ctx = null, target = null;
for (let k = 0; k < nTh; k++) {
  const t = th.rva + 4 + k * 48;
  const rec = { id: u32(t), teb: u64(t + 16), stackStart: u64(t + 24), stackSize: u32(t + 32), stackRva: u32(t + 36), ctxSize: u32(t + 40), ctxRva: u32(t + 44) };
  if (rec.id === threadId) target = rec;
}
const ctxRva = target ? target.ctxRva : ctxDescRva, ctxSize = target ? target.ctxSize : ctxDescSize;
const R = (o) => u32(ctxRva + o);
ctx = {
  Edi: R(0x9c), Esi: R(0xa0), Ebx: R(0xa4), Edx: R(0xa8), Ecx: R(0xac), Eax: R(0xb0),
  Ebp: R(0xb4), Eip: R(0xb8), EFlags: R(0xc0), Esp: R(0xc4),
};

// 内存页
const ml = streams[5];
const nMem = u32(ml.rva);
const mem = [];
for (let k = 0; k < nMem; k++) {
  const m = ml.rva + 4 + k * 16;
  mem.push({ start: u64(m), size: u32(m + 8), rva: u32(m + 12) });
}
const read32 = (va) => {
  for (const r of mem) {
    if (va >= r.start && va + 4 <= r.start + r.size) return u32(r.rva + (va - r.start));
  }
  return null;
};
const inCode = (va) => va >= IMG && va < IMG + 0xaf63a + 0x1000;

console.log("BRIEF " + JSON.stringify({ file, threadId, code: "0x" + code.toString(16), addr: "0x" + addr.toString(16), normAddr: norm(addr), info: info.map(v => "0x" + v.toString(16)), eip: "0x" + ctx.Eip.toString(16), esp: "0x" + ctx.Esp.toString(16) }));

console.log("vbsp base:", "0x" + IMG.toString(16), "size:", "0x" + img.size.toString(16), "modules:", nMod, "memRanges:", nMem);
console.log("registers:", Object.fromEntries(Object.entries(ctx).map(([k, v]) => [k, "0x" + v.toString(16)])));
console.log("EIP norm:", norm(ctx.Eip), "ESP:", "0x" + ctx.Esp.toString(16), "EBP:", "0x" + ctx.Ebp.toString(16));
console.log("mem ranges:", mem.map(r => `${r.start.toString(16)}+${r.size.toString(16)}`).join(" "));

// 栈上代码指针（归一化）
console.log("\n--- stack dwords in vbsp code range (top 80) ---");
for (let va = ctx.Esp; va < ctx.Esp + 0x400; va += 4) {
  const v = read32(va);
  if (v === null) { console.log(va.toString(16), "??"); continue; }
  if (inCode(v)) console.log(`[esp+${(va - ctx.Esp).toString(16)}] ${va.toString(16)} = ${norm(v)}`);
}

// EBP 链回溯
console.log("\n--- EBP chain ---");
let ebp = ctx.Ebp;
for (let i = 0; i < 32 && ebp; i++) {
  const caller = read32(ebp + 4); // return address
  const prev = read32(ebp);
  if (caller === null || prev === null) break;
  console.log(`frame ${i}: ebp=${ebp.toString(16)} ret=${inCode(caller) ? norm(caller) : "0x" + caller.toString(16)}`);
  if (!(prev > ebp && prev < ebp + 0x10000)) break;
  ebp = prev;
}
