import { readFileSync } from "node:fs";
function counts(p) {
  const b = readFileSync(p);
  const o = b.readUInt32LE(12), len = b.readUInt32LE(16);
  const t = b.subarray(o, o + len).toString("latin1");
  const m = {};
  for (const x of t.matchAll(/"classname"\s+"([^"]+)"/g)) m[x[1]] = (m[x[1]] || 0) + 1;
  return m;
}
const a = counts("maps/minimal_l4d2.bsp");
const b = counts("maps/chengdu_min.bsp");
for (const k of [...new Set([...Object.keys(a), ...Object.keys(b)])].sort()) {
  console.log(k, "min", a[k] || 0, "gen", b[k] || 0);
}
