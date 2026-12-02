// 找"细高"笔刷（可能就是你截图里的蓝柱）：xy 占地很小、z 跨度很大
import fs from "node:fs";

const file = process.argv[2];
const text = fs.readFileSync(file, "utf8");
const solids = [];
const re = /solid\s*\{([\s\S]*?)\n\t\}/g;
let m;
while ((m = re.exec(text))) {
  const body = m[1];
  const mats = [...body.matchAll(/"material"\s+"([^"]+)"/g)].map((x) => x[1]);
  const pts = [...body.matchAll(/"plane"\s+"\(([-\d.]+) ([-\d.]+) ([-\d.]+)\)/g)].map((x) => [+x[1], +x[2], +x[3]]);
  if (pts.length < 3) continue;
  const xs = pts.map((p) => p[0]), ys = pts.map((p) => p[1]), zs = pts.map((p) => p[2]);
  const box = [Math.min(...xs), Math.min(...ys), Math.min(...zs), Math.max(...xs), Math.max(...ys), Math.max(...zs)];
  solids.push({ mats: [...new Set(mats)], box });
}

const dz = (s) => s.box[5] - s.box[2];
const wx = (s) => s.box[3] - s.box[0];
const wy = (s) => s.box[4] - s.box[1];

const tall = solids.filter((s) => dz(s) > 1200 && wx(s) < 200 && wy(s) < 200);
console.log(`细高笔刷（z 跨度>1200 且 xy<200）：${tall.length} 个`);
for (const s of tall.slice(0, 12)) {
  const [x0, y0, z0, x1, y1, z1] = s.box;
  console.log(`  [${s.mats.join(",")}] x ${x0.toFixed(0)}..${x1.toFixed(0)} y ${y0.toFixed(0)}..${y1.toFixed(0)} z ${z0.toFixed(0)}..${z1.toFixed(0)}`);
}

const zmax = solids.map((s) => s.box[5]).sort((a, b) => b - a);
console.log("\nz 最高的 10 个笔刷的顶面高度：", zmax.slice(0, 10).map((v) => v.toFixed(0)).join(", "));
const zmin = solids.map((s) => s.box[2]).sort((a, b) => a - b);
console.log("z 最低的 5 个笔刷的底面高度：", zmin.slice(0, 5).map((v) => v.toFixed(0)).join(", "));
