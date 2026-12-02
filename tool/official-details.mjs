// tool/official-details.mjs —— 从 SDK 源 VMF 里学"做图细节"（官图 BSP 里没有 brush 数据）
// 统计：笔刷尺寸分布（墙厚/房间尺度）、层高（z 跨度）、常用材质、灯光数量
import fs from "node:fs";
import { join } from "node:path";

const BASE = "D:/SteamLibrary/steamapps/common/Left 4 Dead 2/sdk_content/mapsrc";
const FILES = [
  "styleguide_urban.vmf",
  "styleguide_semiurban.vmf",
  "styleguide_swamp.vmf",
  "Your_First_L4D_Level_Tutorial/tutorial06b_complete.vmf",
];
const UPM = 39.3700787;

function blocks(text, name) {
  const out = [];
  const re = new RegExp(`(^|[\\s}])${name}\\s*\\{`, "gm");
  let m;
  while ((m = re.exec(text))) {
    const start = text.indexOf(name, m.index);
    let j = text.indexOf("{", start), depth = 0;
    for (; j < text.length; j++) {
      if (text[j] === "{") depth++;
      else if (text[j] === "}") { depth--; if (!depth) break; }
    }
    out.push(text.slice(start, j + 1));
  }
  return out;
}

const wallT = [];      // 墙厚（最小水平尺寸）
const heightZ = [];    // 笔刷高度
const mats = new Map();
let solids = 0;

for (const rel of FILES) {
  const p = join(BASE, rel);
  if (!fs.existsSync(p)) continue;
  const text = fs.readFileSync(p, "utf8");
  for (const sb of blocks(text, "solid")) {
    solids++;
    const zs = [], xs = [], ys = [];
    for (const m of sb.matchAll(/"plane"\s+"\(([-\d.]+) ([-\d.]+) ([-\d.]+)\)/g)) {
      xs.push(+m[1]); ys.push(+m[2]); zs.push(+m[3]);
    }
    for (const m of sb.matchAll(/"material"\s+"([^"]+)"/g)) mats.set(m[1], (mats.get(m[1]) || 0) + 1);
    if (!zs.length) continue;
    const dz = Math.max(...zs) - Math.min(...zs);
    if (dz > 8) heightZ.push(dz);
    const dx = Math.max(...xs) - Math.min(...xs);
    const dy = Math.max(...ys) - Math.min(...ys);
    const thin = Math.max(4, Math.min(dx, dy));
    if (thin <= 64) wallT.push(thin);
  }
}

const hist = (arr, buckets) => {
  const h = new Map();
  for (const v of arr) {
    const b = buckets.find((x) => v <= x) ?? ">max";
    h.set(b, (h.get(b) || 0) + 1);
  }
  return [...h.entries()].sort((a, b) => (a[0] === ">max" ? 1 : b[0] === ">max" ? -1 : a[0] - b[0]));
};

console.log(`样本：${solids} 个笔刷（${FILES.length} 个 SDK 源文件）\n`);
console.log("墙厚分布（units，1m≈39.4）：");
for (const [b, n] of hist(wallT, [8, 16, 24, 32, 48, 64])) console.log(`  ≤${b}: ${n}`);
console.log("\n笔刷高度分布（units）：");
for (const [b, n] of hist(heightZ, [64, 128, 160, 192, 256, 384, 512])) console.log(`  ≤${b}: ${n}`);
console.log("\n常用材质 Top 10：");
for (const [m, n] of [...mats.entries()].sort((a, b) => b[1] - a[1]).slice(0, 10)) console.log(`  ${String(n).padStart(5)}  ${m}`);
console.log(`\n换算：墙厚 16 units ≈ ${(16 / UPM).toFixed(2)} m；层高 160 units ≈ ${(160 / UPM).toFixed(2)} m`);
