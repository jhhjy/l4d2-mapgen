// tool/vmf_bbox.mjs —— 从 VMF 里逐块提取笔刷包围盒
//
// 为什么需要它：之前定位"救援载具在哪"全靠日志里的坐标 + 正则抓顶点，
// 但同一张图里有成千上万个顶点，z 层一撞上别的几何就抓错（直升机那次就是），
// 结果机位全打空。笔刷包围盒是唯一不会骗人的定位依据。
//
// 坑：VMF 里 side 块和 solid 块缩进都是 1 个 tab，用 /^\t\}/ 做惰性匹配会在
// 第一个 side 结束时就把 solid 截断，于是每块笔刷只剩一个面（厚度 0）。
// 这里改成按花括号深度扫描，才是完整的 solid。
//
// 用法：
//   node tool/vmf_bbox.mjs <vmf 路径> [--material 关键字] [--min-size N] [--around x,y] [--radius R] [--limit N]
//   node tool/vmf_bbox.mjs <vmf 路径> --point x,y,z [--point x,y,z ...]
//
// 输出：每块笔刷的 min/max、尺寸、中心、材质（按体积从大到小）
//
// --point 模式（2026-11-20 加）：
//   为什么需要它：--around 是按"包围盒中心距离"筛，skybox 那六块天板包住整张图，
//   于是任何坐标都会命中 2844 块，等于没筛。真正要回答的是"这个点是不是在实心体里"。
//   这里做两件事：①列出包含该点的笔刷（点是否在墙里）；②找出该点下方最高的可站面
//   （用来定机位 z，不要再靠猜地面高度）。
//   笔刷一律是轴对齐矩形，所以用包围盒包含判定是准的。

import { readFileSync } from "node:fs";

const args = process.argv.slice(2);
const vmfPath = args[0];
if (!vmfPath) {
  console.error("用法: node tool/vmf_bbox.mjs <vmf> [--material 关键字] [--min-size N] [--around x,y] [--radius R] [--limit N]");
  process.exit(1);
}
const getOpt = (name, def = null) => {
  const i = args.indexOf(name);
  return i >= 0 && args[i + 1] ? args[i + 1] : def;
};
const matFilter = getOpt("--material", null);
const minSize = Number(getOpt("--min-size", "0"));
const around = getOpt("--around", null);
const radius = Number(getOpt("--radius", "999999"));
const limit = Number(getOpt("--limit", "30"));

// --point 可以重复给多个：node vmf_bbox.mjs x.vmf --point a --point b
const pointArgs = [];
for (let i = 0; i < args.length; i++) {
  if (args[i] === "--point" && args[i + 1]) pointArgs.push(args[i + 1]);
}

const text = readFileSync(vmfPath, "utf8");
const lines = text.split(/\r?\n/);

const PLANE_RE = /"plane" "\((-?[\d.eE+-]+) (-?[\d.eE+-]+) (-?[\d.eE+-]+)\) \((-?[\d.eE+-]+) (-?[\d.eE+-]+) (-?[\d.eE+-]+)\) \((-?[\d.eE+-]+) (-?[\d.eE+-]+) (-?[\d.eE+-]+)\)"/;
const MAT_RE = /"material" "([^"]+)"/;

const boxes = [];
for (let i = 0; i < lines.length; i++) {
  if (lines[i].trim() !== "solid") continue;
  // 跳过到 solid 的 {
  let j = i + 1;
  while (j < lines.length && lines[j].trim() !== "{") j++;
  if (j >= lines.length) break;

  // 从 { 开始按深度收集，直到深度归零
  let depth = 0;
  const body = [];
  let k = j;
  for (; k < lines.length; k++) {
    const t = lines[k];
    for (const ch of t) {
      if (ch === "{") depth++;
      else if (ch === "}") depth--;
    }
    body.push(t);
    if (depth === 0 && k > j) break;
  }
  i = k; // 跳过已消费的行

  const joined = body.join("\n");
  const mm = MAT_RE.exec(joined);
  const mat = mm ? mm[1] : "?";
  if (matFilter && !mat.includes(matFilter)) continue;

  let minx = Infinity, miny = Infinity, minz = Infinity;
  let maxx = -Infinity, maxy = -Infinity, maxz = -Infinity;
  let nPts = 0;
  for (const line of body) {
    const pm = PLANE_RE.exec(line);
    if (!pm) continue;
    for (let q = 0; q < 3; q++) {
      const x = Number(pm[1 + q * 3]);
      const y = Number(pm[2 + q * 3]);
      const z = Number(pm[3 + q * 3]);
      if (x < minx) minx = x; if (x > maxx) maxx = x;
      if (y < miny) miny = y; if (y > maxy) maxy = y;
      if (z < minz) minz = z; if (z > maxz) maxz = z;
      nPts++;
    }
  }
  if (!nPts) continue;

  const sx = maxx - minx, sy = maxy - miny, sz = maxz - minz;
  if (Math.max(sx, sy, sz) < minSize) continue;
  const cxx = (minx + maxx) / 2, cyy = (miny + maxy) / 2, czz = (minz + maxz) / 2;
  if (around) {
    const [ax, ay] = around.split(",").map(Number);
    if (Math.hypot(cxx - ax, cyy - ay) > radius) continue;
  }
  boxes.push({
    min: [minx, miny, minz].map((v) => Math.round(v * 10) / 10),
    max: [maxx, maxy, maxz].map((v) => Math.round(v * 10) / 10),
    size: [sx, sy, sz].map((v) => Math.round(v * 10) / 10),
    center: [cxx, cyy, czz].map((v) => Math.round(v * 10) / 10),
    volume: sx * sy * sz,
    mat,
  });
}

boxes.sort((a, b) => b.volume - a.volume);

// --point 模式：判"点是否在实心体里" + 找脚下可站面
if (pointArgs.length) {
  for (const pa of pointArgs) {
    const [px, py, pz] = pa.split(",").map(Number);
    // ① 包含该点的笔刷（skybox 不算：它只是天板，人站在里面是正常的）
    const hits = boxes.filter((b) => {
      if (b.mat.includes("toolsskybox")) return false;
      return px >= b.min[0] && px <= b.max[0] && py >= b.min[1] && py <= b.max[1] && pz >= b.min[2] && pz <= b.max[2];
    });
    // ② 脚下最高的面：x/y 在该块范围内、顶面 z 低于机位 z 的最大值
    let floor = -Infinity, floorMat = "";
    for (const b of boxes) {
      if (b.mat.includes("toolsskybox")) continue;
      if (px < b.min[0] || px > b.max[0] || py < b.min[1] || py > b.max[1]) continue;
      if (b.max[2] <= pz + 1 && b.max[2] > floor && b.size[0] * b.size[1] > 400) { floor = b.max[2]; floorMat = b.mat; }
    }
    console.log(`点 (${px}, ${py}, ${pz})  实心命中 ${hits.length} 块  脚下最高面 z=${floor === -Infinity ? "无" : floor}  ${floorMat}`);
    hits.sort((a, b) => a.volume - b.volume).slice(0, 5).forEach((b) => {
      console.log(`   包裹: 尺寸 ${b.size.join("×")}  中心(${b.center.join(", ")})  ${b.mat}`);
    });
  }
  process.exit(0);
}

console.log(`匹配笔刷 ${boxes.length} 块（显示前 ${Math.min(limit, boxes.length)}）`);
for (const b of boxes.slice(0, limit)) {
  console.log(
    `  min(${b.min.join(", ")}) max(${b.max.join(", ")}) 尺寸 ${b.size.join("×")}  中心(${b.center.join(", ")})  ${b.mat}`,
  );
}
