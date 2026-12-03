// R338：对比两张 BSP 的实体表（只读，不改任何文件）
// 目的：找出会让客户端在 precache 阶段卡死的差异实体/模型
import fs from 'node:fs';

// VBSP（L4D2 v20/21）头：ident 4 + version 4 + mapRevision 4 = 12 字节，
// 之后是 64 个 lump，每项 16 字节（fileofs 4 + filelen 4 + version 4 + fourCC 4）。
// 注意：lump 表起点是 12，不是 8（12 之前还有 mapRevision 字段，旧笔记写 8 是错的）。
function readLumps(buf) {
  const lumps = [];
  for (let i = 0; i < 64; i++) {
    const o = 12 + i * 16;
    if (o + 16 > buf.length) break;
    lumps.push({
      idx: i,
      offset: buf.readInt32LE(o),
      length: buf.readInt32LE(o + 4),
      version: buf.readInt32LE(o + 8),
    });
  }
  return lumps;
}

// 取 ENTITIES（lump 0）的文本
function entitiesOf(file) {
  const buf = fs.readFileSync(file);
  const lumps = readLumps(buf);
  const ent = lumps[0];
  if (!ent || ent.length <= 0) return { text: '', lumps };
  return { text: buf.subarray(ent.offset, ent.offset + ent.length).toString('utf8'), lumps };
}

// 统计 classname 与 model 出现次数
function tally(text) {
  const cls = new Map();
  const models = new Map();
  for (const m of text.matchAll(/"classname"\s+"([^"]+)"/g)) {
    cls.set(m[1], (cls.get(m[1]) || 0) + 1);
  }
  for (const m of text.matchAll(/"model"\s+"([^"]+)"/g)) {
    models.set(m[1], (models.get(m[1]) || 0) + 1);
  }
  return { cls, models };
}

const [a, b] = process.argv.slice(2);
if (!a || !b) {
  console.error('用法: node r338_ent_diff.mjs <A.bsp> <B.bsp>');
  process.exit(1);
}
const A = entitiesOf(a);
const B = entitiesOf(b);
const ta = tally(A.text);
const tb = tally(B.text);

const count = (t) => [...t.values()].reduce((s, v) => s + v, 0);
console.log(`A=${a}\n  实体数=${count(ta.cls)} 类=${ta.cls.size} 模型数=${count(ta.models)} 唯一模型=${ta.models.size}`);
console.log(`B=${b}\n  实体数=${count(tb.cls)} 类=${tb.cls.size} 模型数=${count(tb.models)} 唯一模型=${tb.models.size}`);

// 只报差异（A 独有 / B 独有 / 数量不同）
const keys = new Set([...ta.cls.keys(), ...tb.cls.keys()]);
const rows = [];
for (const k of keys) {
  const x = ta.cls.get(k) || 0;
  const y = tb.cls.get(k) || 0;
  if (x !== y) rows.push([k, x, y, y - x]);
}
rows.sort((p, q) => Math.abs(q[3]) - Math.abs(p[3]));
console.log('\nclassname 差异（类名  旧A  新B  差）:');
for (const r of rows.slice(0, 25)) console.log(`  ${r[0]}  ${r[1]}  ${r[2]}  ${r[3] > 0 ? '+' : ''}${r[3]}`);

// 模型差异
const mkeys = new Set([...ta.models.keys(), ...tb.models.keys()]);
const mrows = [];
for (const k of mkeys) {
  const x = ta.models.get(k) || 0;
  const y = tb.models.get(k) || 0;
  if (x !== y) mrows.push([k, x, y]);
}
mrows.sort((p, q) => Math.abs(q[2] - q[1]) - Math.abs(p[2] - p[1]));
console.log('\nmodel 差异（前 20）:');
for (const r of mrows.slice(0, 20)) console.log(`  ${r[0]}  ${r[1]} -> ${r[2]}`);

// lump 表对比
console.log('\n非空 lump 对比（idx  A长度  B长度）:');
for (let i = 0; i < 64; i++) {
  const la = A.lumps[i]?.length ?? 0;
  const lb = B.lumps[i]?.length ?? 0;
  if (la || lb) console.log(`  ${String(i).padStart(2)}  ${String(la).padStart(9)}  ${String(lb).padStart(9)}  ${la !== lb ? '<<' : ''}`);
}
