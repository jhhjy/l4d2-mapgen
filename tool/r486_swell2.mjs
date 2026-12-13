// r486_swell2.mjs —— 更「钝」的海面法线（低谐波、低坡度）
// 为什么再改一版：R486 实拍发现，R480 v2 的波组（[2,1]+[4,2]+[6,3]+[7,2] 多阶谐波）
// 在引擎固定的水 UV 尺度下会碎成「鱼鳞/蕾丝」网格，尤其配合 2D 天空盒反射后，
// 整片海像揉皱的塑料膜，而不是水面。真实海面在几百米外看，主要是几条长而缓的浪脊，
// 细节靠掠射角的高光，而不是密集的小碎纹。
// 因此这版只保留 3 个低频分量、把 SLOPE 从 0.92 降到 0.38，让法线更接近「缓坡」。
//
// 约束同上一版：fx/fy 必须整数 → 无缝平铺；sRGB 关闭；切线空间法线编码。
import { writeFileSync, mkdirSync } from "node:fs";
import { join } from "node:path";
import { buildVtf } from "./lib/vtf.mjs";

const SIZE = 512;
const TAU = Math.PI * 2;

// [fx, fy, 相位, 权重]：一条主涌 + 一条同向二阶 + 一条交叉缓浪
const WAVES = [
  [1, 1, 0.0, 1.0],    // 主涌（波长 = 整张贴图）
  [2, 1, 1.7, 0.42],   // 二阶，同向，增加浪脊层次
  [1, -2, 3.4, 0.20],  // 交叉缓浪，破掉规则感
];

function height(u, v) {
  let h = 0;
  for (const [fx, fy, ph, amp] of WAVES) {
    h += amp * Math.sin(TAU * (fx * u + fy * v) + ph);
  }
  return h;
}

const SLOPE = 0.38;          // R480 v2 是 0.92：那版的坡度把法线推到接近 45°，才碎成蕾丝
const eps = 1 / SIZE;

const buf = buildVtf(SIZE, SIZE, (u, v) => {
  const hx = (height(u + eps, v) - height(u - eps, v)) / (2 * eps);
  const hy = (height(u, v + eps) - height(u, v - eps)) / (2 * eps);
  let nx = -hx * SLOPE / (TAU * 8);
  let ny = -hy * SLOPE / (TAU * 8);
  let nz = 1.0;
  const len = Math.sqrt(nx * nx + ny * ny + nz * nz);
  nx /= len; ny /= len; nz /= len;
  return [
    Math.round((nx * 0.5 + 0.5) * 255),
    Math.round((ny * 0.5 + 0.5) * 255),
    Math.round((nz * 0.5 + 0.5) * 255),
  ];
}, { srgb: false, mipmaps: true });

const GAME = "D:/SteamLibrary/steamapps/common/Left 4 Dead 2";
const OUTS = [
  `${GAME}/left4dead2/materials/coord2map`,
  "C:/Users/<user>/Documents/agent-workspace/default-workspace/tool/generated/materials/coord2map",
];

for (const dir of OUTS) {
  mkdirSync(dir, { recursive: true });
  const p = join(dir, "ocean_swell2_normal.vtf");
  writeFileSync(p, buf);
  console.log(`[swell2] 写出 ${p} (${buf.length} B)`);
}
