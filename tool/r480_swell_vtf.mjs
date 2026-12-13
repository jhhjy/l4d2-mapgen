// r480_swell_vtf.mjs —— 自己造一张「大尺度涌浪」法线贴图
// 为什么必须自己造：L4D2 自带的水面法线（water_river_normal_sharp / water_normal_x）都是
// 高频噪声，乘上任何 uv 尺度都只能得到「细盐粒」质感，隔着 1~3 km 看不见起伏。
// 海浪需要的是低频、多方向、可无缝平铺的正弦波叠加。
//
// 关键约束：纹理必须能无缝平铺 → 每个波分量的 (fx, fy) 都取整数（整张图内整数个周期）。
// 编码：切线空间法线，RGB = (nx,ny,nz)*0.5+0.5；sRGB 必须关（法线是线性数据，不能走 sRGB）。
import { writeFileSync, mkdirSync } from "node:fs";
import { join } from "node:path";
import { buildVtf } from "./lib/vtf.mjs";

const SIZE = 512;
const TAU = Math.PI * 2;

// 波分量：[fx, fy, 相位, 权重]；fx/fy 为整数 → 无缝
// 组两簇方向（顺浪 + 交叉浪），再加一条长波长主涌（fx=1 级低频）
// 【R480 v2】改成「长脊主涌 + 轻微角度散开 + 少量交叉碎浪」：
// 第一版六个方向权重接近，出来是各向同性的「皱玻璃」；真实海面是长条状的浪脊。
const WAVES = [
  [2, 1, 0.0, 1.0],    // 主涌（长脊，方向法线 (2,1)）
  [4, 2, 1.3, 0.45],   // 主涌谐波（同向，脊更明确）
  [6, 3, 2.8, 0.24],   // 同向三阶
  [3, 1, 0.6, 0.30],   // 轻微角度散开（约 ±10°）
  [7, 2, 4.0, 0.12],   // 更散的细脊
  [1, -3, 5.1, 0.14],  // 少量交叉碎浪，破掉过分规则
];

// 高度场（只用于求导，不直接出图）
function height(u, v) {
  let h = 0;
  for (const [fx, fy, ph, amp] of WAVES) {
    h += amp * Math.sin(TAU * (fx * u + fy * v) + ph);
  }
  return h;
}

const SLOPE = 0.92; // 整体坡度系数：越大越「起伏」，但太大会像塑料
const eps = 1 / SIZE;

const buf = buildVtf(SIZE, SIZE, (u, v) => {
  // 中心差分求斜率（跨一个像素，保证与贴图采样一致）
  const hx = (height(u + eps, v) - height(u - eps, v)) / (2 * eps);
  const hy = (height(u, v + eps) - height(u, v - eps)) / (2 * eps);
  // 归一化到「每张图一个周期」量级，再乘 SLOPE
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
  "D:/L4D2_Work/R479_gen/all15_cruise_r479s_c1.assets/materials/coord2map",
];

for (const dir of OUTS) {
  mkdirSync(dir, { recursive: true });
  const p = join(dir, "ocean_swell_normal.vtf");
  writeFileSync(p, buf);
  console.log(`[swell] 写出 ${p} (${buf.length} B)`);
}
