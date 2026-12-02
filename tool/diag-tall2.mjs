// 稳健解析 VMF：括号配对找 solid 块，统计尺寸异常（细高 / 超高）以定位"蓝柱"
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
    if (open < 0) break;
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
const flat = [];
for (const body of solids) {
  const mats = [...body.matchAll(/"material"\s+"([^"]+)"/g)].map((x) => x[1]);
  const pts = [...body.matchAll(/\(\s*(-?[\d.]+)\s+(-?[\d.]+)\s+(-?[\d.]+)\s*\)/g)].map((x) => [+x[1], +x[2], +x[3]]);
  if (pts.length < 3) continue;
  const xs = pts.map((p) => p[0]), ys = pts.map((p) => p[1]), zs = pts.map((p) => p[2]);
  const box = [Math.min(...xs), Math.min(...ys), Math.min(...zs), Math.max(...xs), Math.max(...ys), Math.max(...zs)];
  flat.push({ mats: [...new Set(mats)], box, key: body.slice(0, 40) });
}

const dz = (s) => s.box[5] - s.box[2];
const w = (s) => Math.min(s.box[3] - s.box[0], s.box[4] - s.box[1]);
console.log(`笔刷 ${flat.length} 个`);
const tall = flat.filter((s) => dz(s) > 1200 && w(s) < 200);
console.log(`细高：${tall.length}`);
for (const s of tall.slice(0, 12)) {
  const [x0, y0, z0, x1, y1, z1] = s.box;
  console.log(`  [${s.mats.join("|")}] x ${x0.toFixed(0)}..${x1.toFixed(0)} y ${y0.toFixed(0)}..${y1.toFixed(0)} z ${z0.toFixed(0)}..${z1.toFixed(0)}`);
}
const tops = flat.map((s) => s.box[5]).sort((a, b) => b - a);
console.log("顶面最高 8 个：", tops.slice(0, 8).map((v) => v.toFixed(0)).join(", "));
const bots = flat.map((s) => s.box[2]).sort((a, b) => a - b);
console.log("底面最低 5 个：", bots.slice(0, 5).map((v) => v.toFixed(0)).join(", "));
