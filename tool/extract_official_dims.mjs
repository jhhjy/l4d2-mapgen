import { readFileSync, readdirSync } from "node:fs";
import { join } from "node:path";

const dir = "reports/decompiled";
const files = readdirSync(dir).filter((f) => /\.vmf$/i.test(f));

function blocks(text, open, close) {
  const out = [];
  let i = 0;
  while ((i = text.indexOf(open, i)) >= 0) {
    let j = i + open.length, depth = 1;
    while (j < text.length && depth > 0) {
      if (text.startsWith(open, j)) { depth++; j += open.length; continue; }
      if (text.startsWith(close, j)) { depth--; j += close.length; continue; }
      j++;
    }
    out.push(text.slice(i + open.length, j - close.length));
    i = j;
  }
  return out;
}
function bboxFromEntity(e) {
  const solids = blocks(e, "solid\n\t{", "\n\t}");
  const pts = [];
  for (const s of solids) {
    for (const m of s.matchAll(/"plane"\s+"\(([-\d.]+) ([-\d.]+) ([-\d.]+)\) \(([-\d.]+) ([-\d.]+) ([-\d.]+)\) \(([-\d.]+) ([-\d.]+) ([-\d.]+)\)"/g)) {
      for (let k = 1; k <= 7; k += 3) pts.push([+m[k], +m[k + 1], +m[k + 2]]);
    }
  }
  if (!pts.length) return null;
  const xs = pts.map((p) => p[0]), ys = pts.map((p) => p[1]), zs = pts.map((p) => p[2]);
  return [Math.max(...xs) - Math.min(...xs), Math.max(...ys) - Math.min(...ys), Math.max(...zs) - Math.min(...zs)];
}
const stats = { door: [], ladder: [], precip: [], water: [] };
for (const f of files) {
  const text = readFileSync(join(dir, f), "utf8");
  const ents = blocks(text, "entity\n{", "\n}");
  for (const e of ents) {
    const cls = e.match(/"classname"\s+"([^"]+)"/)?.[1];
    if (!cls) continue;
    let key = null;
    if (cls === "func_door" || cls === "func_door_rotating") key = "door";
    else if (cls === "func_simpleladder") key = "ladder";
    else if (cls === "func_precipitation") key = "precip";
    else if (cls === "func_water") key = "water";
    if (!key) continue;
    const b = bboxFromEntity(e);
    if (b) stats[key].push(b.map((v) => Math.round(v)));
  }
}
function hist(arr, idx) {
  const m = new Map();
  for (const x of arr) m.set(x[idx], (m.get(x[idx]) || 0) + 1);
  return [...m.entries()].sort((a, b) => b[1] - a[1]).slice(0, 8);
}
for (const k of Object.keys(stats)) {
  console.log("==", k, "count", stats[k].length);
  for (const i of [0, 1, 2]) console.log(" dim", i, JSON.stringify(hist(stats[k], i)));
}
