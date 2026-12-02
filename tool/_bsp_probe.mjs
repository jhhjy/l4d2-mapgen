import { readFileSync } from "node:fs";
const p = process.argv[2];
const b = readFileSync(p);
const LUMPS = 12;
function lump(i) {
  const o = LUMPS + i * 16;
  return { ofs: b.readUInt32LE(o), len: b.readUInt32LE(o + 4), ver: b.readUInt32LE(o + 8) };
}
for (let i = 0; i < 8; i++) console.log(i, lump(i));
// entities
const e = lump(0);
const ent = b.subarray(e.ofs, e.ofs + e.len).toString("latin1");
console.log("entities head:", ent.slice(0, 200).replace(/\n/g, " | "));
console.log("class counts:", [...ent.matchAll(/"classname"\s+"([^"]+)"/g)].reduce((a, m) => { a[m[1]] = (a[m[1]] || 0) + 1; return a; }, {}));
console.log("ladders:", (ent.match(/func_ladder|info_ladder|func_useableladder/g) || []).length);
// texdata raw names
const td = lump(2);
console.log("texdata len", td.len, "count", td.len / 32);
for (let i = 0; i < Math.min(8, td.len / 32); i++) {
  const o = td.ofs + i * 32;
  console.log("tex", i, JSON.stringify(b.subarray(o, o + 64).toString("latin1").replace(/\0/g, ".")));
}
