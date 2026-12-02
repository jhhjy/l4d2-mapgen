// 诊断：找出材质为天空盒/水、且 AABB 落在可玩区域内部的笔刷（蓝色柱子嫌疑）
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
  if (!pts.length) continue;
  const xs = pts.map((p) => p[0]), ys = pts.map((p) => p[1]), zs = pts.map((p) => p[2]);
  solids.push({
    mats: [...new Set(mats)],
    box: [Math.min(...xs), Math.min(...ys), Math.min(...zs), Math.max(...xs), Math.max(...ys), Math.max(...zs)],
  });
}

const isSky = (s) => s.mats.some((x) => /toolsskybox/i.test(x));
const isWater = (s) => s.mats.some((x) => /water|sewage/i.test(x));

const sky = solids.filter(isSky);
const water = solids.filter(isWater);
console.log(`总笔刷 ${solids.length}｜天空盒 ${sky.length}｜水面 ${water.length}`);

const tall = sky.filter((s) => (s.box[5] - s.box[2]) > 2000 && (s.box[3] - s.box[0]) < 200 && (s.box[4] - s.box[1]) < 200);
console.log(`\n细高天空盒柱（可能就是你看到的蓝柱）：${tall.length} 根`);
for (const s of tall.slice(0, 10)) {
  const [x0, y0, z0, x1, y1, z1] = s.box;
  console.log(`  x ${x0.toFixed(0)}..${x1.toFixed(0)}  y ${y0.toFixed(0)}..${y1.toFixed(0)}  z ${z0.toFixed(0)}..${z1.toFixed(0)}`);
}

// 统计天空盒笔刷的尺寸分布，看看有没有"薄片立在小范围内"
const thinTall = sky.filter((s) => (s.box[5] - s.box[2]) > 1500);
console.log(`\n高度 >1500 的天空盒笔刷：${thinTall.length} 个`);
