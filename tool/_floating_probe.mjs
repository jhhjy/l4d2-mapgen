import { readFileSync } from "node:fs";
const lines = readFileSync("maps/xian_8548.vmf", "utf8").split(/\r?\n/);
const out = [];
for (let i = 0; i < lines.length; i++) {
  if (lines[i].trim() !== "solid") continue;
  let d = 0, k = i; const mats = [], pts = [];
  for (; k < lines.length; k++) {
    const t = lines[k].trim();
    const mm = t.match(/"material"\s+"([^"]+)"/); if (mm) mats.push(mm[1]);
    const pm = t.match(/\(([-\d.]+) ([-\d.]+) ([-\d.]+)\)/); if (pm) pts.push([+pm[1], +pm[2], +pm[3]]);
    for (const ch of lines[k]) { if (ch === "{") d++; else if (ch === "}") d--; }
    if (k > i && d <= 0) break;
  }
  i = k; if (pts.length < 4) continue;
  const xs = pts.map((p) => p[0]), ys = pts.map((p) => p[1]), zs = pts.map((p) => p[2]);
  const b = { x0: Math.min(...xs), x1: Math.max(...xs), y0: Math.min(...ys), y1: Math.max(...ys), z0: Math.min(...zs), z1: Math.max(...zs), mats };
  b.area = (b.x1 - b.x0) * (b.y1 - b.y0);
  out.push(b);
}
const roofs = out.filter((b) => b.mats.some((m) => /roof/i.test(m)));
console.log("roof solids", roofs.length);
for (const b of roofs.sort((a, c) => c.area - a.area).slice(0, 15)) console.log([b.x0, b.y0, b.z0, b.x1, b.y1, b.z1].map((v) => Math.round(v)).join(" "), "area", Math.round(b.area), b.mats[0]);
const high = out.filter((b) => b.z0 > 4000 && b.area > 50000);
console.log("high large", high.length);
for (const b of high.sort((a, c) => c.area - a.area).slice(0, 15)) console.log([b.x0, b.y0, b.z0, b.x1, b.y1, b.z1].map((v) => Math.round(v)).join(" "), "area", Math.round(b.area), b.mats[0]);
