// 按材质列 world 笔刷的包围盒，可按 z 区间过滤（补 vmf_bbox 没有的 z 过滤）
// 用法：node tool\mat_scan.mjs <vmf> <材质关键字> [--zmin Z] [--zmax Z] [--min-size N]
import fs from "node:fs";

const args = process.argv.slice(2);
const file = args[0];
const key = (args[1] || "").toLowerCase();
const zi = args.indexOf("--zmin"), za = args.indexOf("--zmax"), si = args.indexOf("--min-size");
const zmin = zi >= 0 ? Number(args[zi + 1]) : -1e9;
const zmax = za >= 0 ? Number(args[za + 1]) : 1e9;
const minSize = si >= 0 ? Number(args[si + 1]) : 0;

const text = fs.readFileSync(file, "utf8").replace(/\r/g, "");
const lines = text.split("\n");
const P = /\(([-\d.]+) ([-\d.]+) ([-\d.]+)\)/g;

// 逐行扫：遇到 \tsolid 开始收集，遇到 \t} 结束（solid 内没有更深的实体层级）
let cur = null;
const out = [];
for (const line of lines) {
  const t = line.trim();
  if (t === "solid") { cur = []; continue; }
  if (cur) {
    if (t === "}") { out.push(cur.join("\n")); cur = null; continue; }
    cur.push(line);
  }
}

let n = 0;
for (const s of out) {
  if (!s.toLowerCase().includes(key)) continue;
  let x0 = 1e9, y0 = 1e9, z0 = 1e9, x1 = -1e9, y1 = -1e9, z1 = -1e9, hit = false;
  let m;
  P.lastIndex = 0;
  for (const ln of s.split("\n")) {
    if (!ln.includes("plane")) continue;
    P.lastIndex = 0;
    while ((m = P.exec(ln))) {
      hit = true;
      const x = +m[1], y = +m[2], z = +m[3];
      x0 = Math.min(x0, x); x1 = Math.max(x1, x);
      y0 = Math.min(y0, y); y1 = Math.max(y1, y);
      z0 = Math.min(z0, z); z1 = Math.max(z1, z);
    }
  }
  if (!hit) continue;
  if (z1 < zmin || z0 > zmax) continue;
  const sx = x1 - x0, sy = y1 - y0, sz = z1 - z0;
  if (Math.max(sx, sy, sz) < minSize) continue;
  n++;
  const mats = [];
  const re = /"material"\s+"([^"]+)"/g; let mm;
  while ((mm = re.exec(s))) if (!mats.includes(mm[1])) mats.push(mm[1]);
  console.log(`(${x0.toFixed(0)},${y0.toFixed(0)},${z0.toFixed(0)})~(${x1.toFixed(0)},${y1.toFixed(0)},${z1.toFixed(0)})  ${sx.toFixed(0)}x${sy.toFixed(0)}x${sz.toFixed(0)}  [${mats.join(",")}]`);
}
console.log(`\n# 命中 ${n} 块`);
