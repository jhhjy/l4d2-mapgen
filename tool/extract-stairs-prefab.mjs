import { readFileSync, writeFileSync, mkdirSync } from "node:fs";
const t = readFileSync("reports/decompiled/c1m1_hotel.vmf", "utf8");

function solidBlocks(text) {
  const out = [];
  let idx = 0;
  while ((idx = text.indexOf("solid", idx)) >= 0) {
    const brace = text.indexOf("{", idx);
    if (brace < 0) continue;
    let d = 0, e = brace;
    for (; e < text.length; e++) {
      if (text[e] === "{") d++;
      else if (text[e] === "}") { d--; if (d === 0) break; }
    }
    out.push(text.slice(idx, e + 1));
    idx = e + 1;
  }
  return out;
}

const solids = [];
for (const s of solidBlocks(t)) {
  const pts = [...s.matchAll(/\(([-\d.]+) ([-\d.]+) ([-\d.]+)\)/g)].map((m) => [+m[1], +m[2], +m[3]]);
  if (pts.length < 4) continue;
  const xs = pts.map((p) => p[0]), ys = pts.map((p) => p[1]), zs = pts.map((p) => p[2]);
  const bb = { x0: Math.min(...xs), x1: Math.max(...xs), y0: Math.min(...ys), y1: Math.max(...ys), z0: Math.min(...zs), z1: Math.max(...zs) };
  bb.w = bb.x1 - bb.x0; bb.d = bb.y1 - bb.y0; bb.h = bb.z1 - bb.z0;
  const mat = (s.match(/"material"\s+"([^"]+)"/) || [])[1] || "";
  solids.push({ text: s, bb, mat });
}

// 找台阶：薄、长条、宽 80~320，深 16~64，高 6~20
const steps = solids.filter((s) => s.bb.h >= 6 && s.bb.h <= 20 && s.bb.w >= 80 && s.bb.w <= 320 && s.bb.d >= 16 && s.bb.d <= 64);
console.log("step candidates", steps.length);

// 聚类：同 x 范围、y 逐步推进、z 逐步升高，至少 6 级
const clusters = [];
for (const s of steps) {
  let placed = false;
  for (const c of clusters) {
    const last = c[c.length - 1];
    const sameX = Math.abs(s.bb.x0 - last.bb.x0) < 24 && Math.abs(s.bb.x1 - last.bb.x1) < 24;
    const dy = s.bb.y0 - last.bb.y0, dz = s.bb.z0 - last.bb.z0;
    if (sameX && dy > 8 && dy < 64 && dz > 4 && dz < 24) { c.push(s); placed = true; break; }
  }
  if (!placed) clusters.push([s]);
}
clusters.sort((a, b) => b.length - a.length);
const best = clusters[0];
console.log("best flight steps", best ? best.length : 0);
if (best) {
  const bb = { x0: Math.min(...best.map((s) => s.bb.x0)), x1: Math.max(...best.map((s) => s.bb.x1)), y0: Math.min(...best.map((s) => s.bb.y0)), y1: Math.max(...best.map((s) => s.bb.y1)), z0: Math.min(...best.map((s) => s.bb.z0)), z1: Math.max(...best.map((s) => s.bb.z1)) };
  console.log("flight bbox", JSON.stringify(bb));
  console.log("step h", best.map((s) => s.bb.h.toFixed(0)).join(","));
  console.log("materials", [...new Set(best.map((s) => s.mat))].join(","));
  mkdirSync("tool/prefabs", { recursive: true });
  writeFileSync("tool/prefabs/stairs_c1m1.txt", best.map((s) => s.text).join("\n"), "utf8");
  writeFileSync("tool/prefabs/stairs_c1m1.json", JSON.stringify({ bbox: bb, steps: best.length, materials: [...new Set(best.map((s) => s.mat))] }, null, 2), "utf8");
}
