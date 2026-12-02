import { readFileSync } from "node:fs";
const j = JSON.parse(readFileSync("maps/campaign/skyscraper_c1.json", "utf8"));
const [sx, sy] = j.spawn;
const lines = readFileSync("maps/campaign/skyscraper_c1.vmf", "utf8").split(/\r?\n/);
const solids = [];
for (let i = 0; i < lines.length; i++) {
  if (lines[i].trim() !== "solid") continue;
  let d = 0, k = i;
  const pts = [];
  for (; k < lines.length; k++) {
    const t = lines[k].trim();
    if (t.startsWith('"plane"')) {
      const m = t.match(/\(([-\d.]+) ([-\d.]+) ([-\d.]+)\)/);
      if (m) pts.push([+m[1], +m[2], +m[3]]);
    }
    for (const ch of lines[k]) { if (ch === "{") d++; else if (ch === "}") d--; }
    if (k > i && d <= 0) break;
  }
  i = k;
  if (pts.length < 4) continue;
  const xs = pts.map((p) => p[0]), ys = pts.map((p) => p[1]), zs = pts.map((p) => p[2]);
  const b = { x0: Math.min(...xs), x1: Math.max(...xs), y0: Math.min(...ys), y1: Math.max(...ys), z0: Math.min(...zs), z1: Math.max(...zs) };
  if (sx >= b.x0 - 400 && sx <= b.x1 + 400 && sy >= b.y0 - 400 && sy <= b.y1 + 400) solids.push(b);
}
solids.sort((a, b) => a.z0 - b.z0);
console.log("spawn", sx, sy, "solids near", solids.length);
for (const b of solids.slice(0, 30)) console.log(b.x0.toFixed(0), b.y0.toFixed(0), b.z0.toFixed(0), "->", b.x1.toFixed(0), b.y1.toFixed(0), b.z1.toFixed(0));

