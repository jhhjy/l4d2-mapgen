// 朴素但正确的 VMF solid 解析：按花括号配平切出"每个 solid 块"，再按材质/尺寸筛选
// 用法：node tool\mat_solids.mjs <vmf> <材质关键字> [--min-size N] [--zmin Z] [--zmax Z]
import fs from "node:fs";

const [file, key = ""] = process.argv.slice(2);
const args = process.argv.slice(2);
const opt = (k, d) => { const i = args.indexOf(k); return i >= 0 ? Number(args[i + 1]) : d; };
const minSize = opt("--min-size", 0);
const zmin = opt("--zmin", -1e9);
const zmax = opt("--zmax", 1e9);

const lines = fs.readFileSync(file, "utf8").replace(/\r/g, "").split("\n");
const P = /\(([-\d.]+) ([-\d.]+) ([-\d.]+)\)/g;

const solids = [];
let buf = null, depth = 0;
for (const ln of lines) {
  const t = ln.trim();
  if (!buf && t === "solid") { buf = []; depth = 0; }
  if (!buf) continue;
  if (t === "{") depth++;
  if (t === "}") depth--;
  buf.push(ln);
  if (depth === 0 && buf.length > 1) { solids.push(buf.join("\n")); buf = null; }
}

const hits = [];
for (const s of solids) {
  if (!s.toLowerCase().includes(key.toLowerCase())) continue;
  let x0 = 1e9, y0 = 1e9, z0 = 1e9, x1 = -1e9, y1 = -1e9, z1 = -1e9;
  const plane = /"plane"\s+"\(([-\d.]+) ([-\d.]+) ([-\d.]+)\)\s+\(([-\d.]+) ([-\d.]+) ([-\d.]+)\)\s+\(([-\d.]+) ([-\d.]+) ([-\d.]+)\)"/g;
  let m;
  while ((m = plane.exec(s))) {
    const nums = m.slice(1, 10).map(Number);
    for (let i = 0; i < 9; i += 3) {
      const x = nums[i], y = nums[i + 1], z = nums[i + 2];
      x0 = Math.min(x0, x); x1 = Math.max(x1, x);
      y0 = Math.min(y0, y); y1 = Math.max(y1, y);
      z0 = Math.min(z0, z); z1 = Math.max(z1, z);
    }
  }
  if (x0 === 1e9) continue;
  if (z1 < zmin || z0 > zmax) continue;
  const sx = x1 - x0, sy = y1 - y0, sz = z1 - z0;
  if (Math.max(sx, sy, sz) < minSize) continue;
  const mats = [...s.matchAll(/"material"\s+"([^"]+)"/g)].map((n) => n[1]);
  const bag = {};
  for (const mm of mats) bag[mm] = (bag[mm] || 0) + 1;
  hits.push({ sx, sy, sz, x0, y0, z0, x1, y1, z1, bag });
}

console.log(`匹配 solid ${hits.length} 块（全部 solid ${solids.length}）`);
hits.sort((a, b) => Math.max(b.sx, b.sy, b.sz) - Math.max(a.sx, a.sy, a.sz));
for (const h of hits.slice(0, 40)) {
  console.log(`(${h.x0.toFixed(0)},${h.y0.toFixed(0)},${h.z0.toFixed(0)})~(${h.x1.toFixed(0)},${h.y1.toFixed(0)},${h.z1.toFixed(0)})  ${h.sx.toFixed(0)}x${h.sy.toFixed(0)}x${h.sz.toFixed(0)}  ${JSON.stringify(h.bag)}`);
}
