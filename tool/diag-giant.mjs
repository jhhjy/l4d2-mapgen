// 找出这张图里"异常巨大"的笔刷（整图级盒子），用于定位"整个地图变成一个房间"的问题
import fs from "node:fs";

const file = process.argv[2];
const text = fs.readFileSync(file, "utf8");

function blocks(src, name) {
  const out = [];
  let i = 0;
  while (true) {
    const k = src.indexOf(name, i);
    if (k < 0) break;
    const open = src.indexOf("{", k);
    let depth = 0, j = open;
    for (; j < src.length; j++) {
      if (src[j] === "{") depth++;
      else if (src[j] === "}") { depth--; if (depth === 0) break; }
    }
    out.push(src.slice(open, j + 1));
    i = j + 1;
  }
  return out;
}

const solids = blocks(text, "solid");
const rows = [];
for (const body of solids) {
  const mats = [...body.matchAll(/"material"\s+"([^"]+)"/g)].map((m) => m[1]);
  const pts = [...body.matchAll(/\(\s*(-?[\d.]+)\s+(-?[\d.]+)\s+(-?[\d.]+)\s*\)/g)].map((x) => [+x[1], +x[2], +x[3]]);
  if (pts.length < 3) continue;
  const xs = pts.map((p) => p[0]), ys = pts.map((p) => p[1]), zs = pts.map((p) => p[2]);
  const w = Math.max(...xs) - Math.min(...xs);
  const d = Math.max(...ys) - Math.min(...ys);
  const h = Math.max(...zs) - Math.min(...zs);
  rows.push({ mats: [...new Set(mats)], w, d, h, box: [Math.min(...xs), Math.min(...ys), Math.min(...zs), Math.max(...xs), Math.max(...ys), Math.max(...zs)] });
}

rows.sort((a, b) => (b.w * b.d) - (a.w * a.d));
console.log(`笔刷 ${rows.length} 个，最大的 8 个（按水平面积）：`);
for (const r of rows.slice(0, 8)) {
  console.log(`  ${r.w.toFixed(0)}×${r.d.toFixed(0)}×${r.h.toFixed(0)}  [${r.mats.slice(0, 2).join("|")}]  x ${r.box[0].toFixed(0)}..${r.box[3].toFixed(0)} y ${r.box[1].toFixed(0)}..${r.box[4].toFixed(0)} z ${r.box[2].toFixed(0)}..${r.box[5].toFixed(0)}`);
}
