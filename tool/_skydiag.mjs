import { readFileSync } from "node:fs";
const vmf = readFileSync(process.argv[2], "utf8");
const blocks = vmf.split(/\r?\n/);
const solids = [];
for (let i = 0; i < blocks.length; i++) {
  if (blocks[i].trim() !== "solid") continue;
  let depth = 0, k = i; const mats = [], pts = [];
  for (; k < blocks.length; k++) {
    const t = blocks[k].trim();
    if (t.startsWith('"material"')) mats.push(t.split('"')[3]);
    if (t.startsWith('"plane"')) { const m = t.match(/\(([-\d.]+) ([-\d.]+) ([-\d.]+)\)/); if (m) pts.push([+m[1], +m[2], +m[3]]); }
    for (const ch of blocks[k]) { if (ch === "{") depth++; else if (ch === "}") depth--; }
    if (k > i && depth <= 0) break;
  }
  i = k;
  if (!mats.length || pts.length < 4) continue;
  if (!mats.every((m) => /TOOLSSKYBOX/i.test(m))) continue;
  const xs = pts.map((p) => p[0]), ys = pts.map((p) => p[1]);
  solids.push({ x0: Math.min(...xs), x1: Math.max(...xs), y0: Math.min(...ys), y1: Math.max(...ys) });
}
const edges = (key) => { const m = new Map(); for (const s of solids) for (const v of [s[key + "0"], s[key + "1"]]) m.set(v, (m.get(v) || 0) + 1); return [...m.entries()].sort((a, b) => b[1] - a[1]).slice(0, 12); };
console.log("sky solids", solids.length);
console.log("top x values", edges("x"));
console.log("top y values", edges("y"));
console.log("sample", solids.slice(0, 8));
