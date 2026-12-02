import { readFileSync } from "node:fs";
const lines = readFileSync("maps/xian_8548.vmf", "utf8").split(/\r?\n/);
const out = [];
for (let i = 0; i < lines.length; i++) {
  if (lines[i].trim() !== "solid") continue;
  let d = 0, k = i;
  const pts = [], mats = [];
  for (; k < lines.length; k++) {
    const t = lines[k].trim();
    if (t.startsWith('"material"')) mats.push(t.split('"')[3]);
    if (t.startsWith('"plane"')) { const m = t.match(/\(([-\d.]+) ([-\d.]+) ([-\d.]+)\)/); if (m) pts.push([+m[1], +m[2], +m[3]]); }
    for (const ch of lines[k]) { if (ch === "{") d++; else if (ch === "}") d--; }
    if (k > i && d <= 0) break;
  }
  i = k;
  if (pts.length < 4 || !mats.some((x) => /cinderwall/.test(x))) continue;
  const xs = pts.map((p) => p[0]), ys = pts.map((p) => p[1]), zs = pts.map((p) => p[2]);
  out.push({ x0: Math.min(...xs), x1: Math.max(...xs), y0: Math.min(...ys), y1: Math.max(...ys), z0: Math.min(...zs), z1: Math.max(...zs), mats: [...new Set(mats)] });
}
console.log("cinderwall solids:", out.length);
for (const b of out.slice(0, 16)) console.log([b.x0, b.y0, b.z0, b.x1, b.y1, b.z1].map((v) => v.toFixed(0)).join(" "));
