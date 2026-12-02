import { readFileSync } from "node:fs";
const t = readFileSync("maps/xian_8548.vmf", "utf8");
const sx = 4078.42, sy = -152.71;
let idx = 0, n = 0;
while ((idx = t.indexOf("solid", idx)) >= 0) {
  const b = t.indexOf("{", idx);
  if (b < 0) break;
  let d = 0, e = b;
  for (; e < t.length; e++) { if (t[e] === "{") d++; else if (t[e] === "}") { d--; if (d === 0) break; } }
  const s = t.slice(b, e + 1);
  const pts = [...s.matchAll(/\(([-\d.]+) ([-\d.]+) ([-\d.]+)\)/g)].map((m) => [+m[1], +m[2], +m[3]]);
  if (pts.length >= 4) {
    const xs = pts.map((p) => p[0]), ys = pts.map((p) => p[1]), zs = pts.map((p) => p[2]);
    const x0 = Math.min(...xs), x1 = Math.max(...xs), y0 = Math.min(...ys), y1 = Math.max(...ys), z0 = Math.min(...zs), z1 = Math.max(...zs);
    const cx = (x0 + x1) / 2, cy = (y0 + y1) / 2;
    if (Math.hypot(cx - sx, cy - sy) < 500 && n < 40) {
      const mats = [...new Set([...s.matchAll(/"material"\s+"([^"]+)"/g)].map((m) => m[1]))];
      console.log([x0, y0, z0, x1, y1, z1].map((v) => Math.round(v)).join(" "), "|", mats.join(","));
      n++;
    }
  }
  idx = e + 1;
}
