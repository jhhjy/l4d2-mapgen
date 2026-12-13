// tool/lib/skybox.mjs —— 程序化日间天空盒（R359 定版：sky 着色器 + 亮度补偿）
//
// 为什么自己生成而不是用官方天空盒：
//   游戏自带的天空盒全是夜、黄昏或黎明，没有一套白天。天空岛要「天上花园」、
//   邮轮要「海面白昼」，必须自造。
//
// 【R359 关键结论：前两版为什么都不对】
//   R358 末段改用 UnlitGeneric，天空"能渲染出来"，但实拍证明那不是天空：
//   抬头看到的是一块带直边的方块（up 面材质贴在真实几何上的样子），四周是均匀灰。
//   原因：UnlitGeneric 不是天空着色器，引擎不把它当穹顶画，只当普通材质贴在天空刷面上。
//   换成 sky 着色器后实拍是干净穹顶、无方块边。
//   代价：sky 着色器会把贴图整体提亮（实测约 1.78 倍，基本是线性倍乘、不改色相），
//   所以补偿方式就是「贴图先除 1.78」，也就是下面的 GAIN。
//
// 两个设计：
//   1) 颜色只依赖方向向量的 Z 分量（仰角）。渐变与六面朝向约定无关，棱边两侧 Z 分量
//      天然相同 → 不会露缝。这也是不做「一朵朵具象云」的原因：具象云依赖方位角，
//      一旦引擎六面朝向与假设不一致就在棱上错位。
//   2) 256×256，天空是低频渐变，足够。

import { mkdirSync, writeFileSync } from "node:fs";
import { join } from "node:path";
import { buildVtf } from "./vtf.mjs";

// 天空盒名字。worldspawn 的 skyname 直接写这个，材质落在 materials/skybox/<名字><面>.vmt
// 【长度必须 16 字符】原名 sky_l4d_c1_1_hdr / sky_l4d_c1_2_hdr 正好 16 字符；
// 换成等长名字后 BSP 实体块长度不变、BSP 体积不变，已生成的 NAV（头里 offset12 记录
// BSP 长度）继续有效，省掉每关 6~7 分钟重建。
export const DAY_SKY_NAME = "sky_garden_day01";   // 天空岛：天上花园的日间天空
export const SEA_SKY_NAME = "sky_ocean_day001";   // 邮轮：海面白昼天空

const SIZE = 256;

// sky 着色器的亮度补偿。实测它对贴图约做 1.78 倍线性提亮，
// 所以把调色板整体除以 1.78，进游戏后才是我们想要的颜色。
// 【R480 修正】R359 的结论是「sky 着色器把贴图整体提亮约 1.78 倍」，注释里也写了
// 补偿方式应该是「贴图先除 1.78」，但 GAIN 一直被留在 1.0，等于补偿从未生效：
// 地平线色标 198~224 × 1.78 = 352~399，全部溢出 8 位色阶被夹到 255，
// 于是海天分界处永远是纯白 —— 这正是用户说的「曝光糟糕」。
// 这里改回 1/1.78 ≈ 0.56，并在下面把云带强度加大，让天空有可辨识的结构。
const GAIN = 0.56;

// 依据：把六面涂成纯灰后，面与面之间的亮线完全消失（同窗口 179~187，±4 噪声）；
// 换回渐变调色板亮线立刻回来（206~232）。说明亮线不是几何重绘，而是面边界处
// 屏幕空间 UV 导数断掉、采样被迫落到粗 mip，粗 mip 是整面/整盒的平均色（亮且灰），
// 于是蓝天上被压出一条 1 像素白线。mipCount=1 后 LOD 恒为 0，采样只用到原分辨率，
// 六面共边两侧本来就按同一方向取色，缝自然消失。

// 六个面的方向映射（D3D 立方体常见约定）。
// 因为颜色只取 Z 分量，即使某个面的水平朝向假设反了，也不影响渐变连续性。
const FACES = ["ft", "bk", "lf", "rt", "up", "dn"];

function faceDirection(face, u, v) {
  // u、v 取 0..1，转成 -1..1
  const s = u * 2 - 1;
  const t = v * 2 - 1; // v 向下增大
  // 侧面的「上下」必须映射到 v，也就是 dz = -t。
  // R358 第一版把 ft/bk 的 dz 写成 u（横向渐变），预览图一眼看出两张侧面是横条纹，已改。
  switch (face) {
    case "ft": return [1, -s, -t];
    case "bk": return [-1, s, -t];
    case "rt": return [s, 1, -t];
    case "lf": return [-s, -1, -t];
    case "up": return [s, -t, 1];
    default: return [s, t, -1]; // dn
  }
}

// 色标：garden = 天上花园（偏青、地平线泛绿白）；ocean = 海上白昼（饱和海蓝 + 暖白地平线）
// 这里的数值是「进游戏后想看到的颜色」，GAIN 在 skyColorAt 里统一施加。
const PALETTES = {
  garden: [
    [-1.0, [170, 196, 222]], // 正下方：云顶的浅青（通常被云海挡住）
    [-0.30, [166, 192, 218]], // 地平线以下的薄雾
    [0.0, [160, 198, 238]], // 地平线：亮蓝白
    [0.12, [120, 180, 248]], // 低空：平时看到最多的部分，饱和蓝
    [0.32, [80, 155, 250]], // 中低空
    [0.55, [55, 135, 255]], // 中空
    [0.78, [40, 120, 255]], // 高空
    [1.0, [30, 105, 255]], // 天顶：最饱和的蓝
  ],
  ocean: [
    [-1.0, [186, 202, 216]], // 正下方：海面反射的青灰
    [-0.28, [190, 206, 218]], // 地平线以下的湿雾
    [0.0, [198, 212, 224]], // 地平线：暖白（海天分界线的亮带）
    [0.10, [170, 202, 236]], // 低空：雾散开的浅蓝
    [0.30, [110, 170, 242]], // 中低空
    [0.55, [72, 138, 248]], // 中空
    [0.80, [50, 112, 242]], // 高空
    [1.0, [36, 96, 236]], // 天顶：深海蓝
  ],
};

function skyColorAt(h, palette) {
  const key = palette || "garden";
  const STOPS = PALETTES[key] || PALETTES.garden;
  let i = 0;
  while (i < STOPS.length - 2 && h > STOPS[i + 1][0]) i++;
  const h0 = STOPS[i][0], c0 = STOPS[i][1];
  const h1 = STOPS[i + 1][0], c1 = STOPS[i + 1][1];
  const k = Math.max(0, Math.min(1, (h - h0) / (h1 - h0)));
  let r = c0[0] + (c1[0] - c0[0]) * k;
  let g = c0[1] + (c1[1] - c0[1]) * k;
  let b = c0[2] + (c1[2] - c0[2]) * k;

  // 卷云：两条绕天顶的极淡亮带，只与仰角有关，所以天然无缝。
  // 花园天把云放在中高空；海面天把其中一条压低到 0.28，做出「远处海平线上的云堤」。
  let lift;
  if (key === "ocean") {
    // 【R480】原值 9/4 在 0.56 的 GAIN 下只剩 ±5 个色阶，屏幕上看不出来；
    // 放大到 22/12，并把正弦扰动加到 2.5，才有能被眼睛识别的云堤与卷云层次。
    lift =
      Math.exp(-Math.pow((h - 0.28) / 0.09, 2)) * 22.0 + // 云堤
      Math.exp(-Math.pow((h - 0.62) / 0.06, 2)) * 12.0 + // 高空卷云
      Math.sin(h * 22.0) * 2.5;
  } else {
    lift =
      Math.exp(-Math.pow((h - 0.46) / 0.10, 2)) * 7.0 +
      Math.exp(-Math.pow((h - 0.72) / 0.07, 2)) * 5.0 +
      Math.sin(h * 26.0) * 1.2;
  }
  // 先叠加云带，再统一乘 GAIN（补偿 sky 着色器的提亮），最后夹到 0..255
  r = (r + lift) * GAIN;
  g = (g + lift * 0.98) * GAIN;
  b = (b + lift * 0.90) * GAIN;
  return [
    Math.round(Math.max(0, Math.min(255, r))),
    Math.round(Math.max(0, Math.min(255, g))),
    Math.round(Math.max(0, Math.min(255, b))),
  ];
}

/**
 * 在指定 materials/skybox 目录下生成六个面（.vtf + .vmt）。
 * @param {string} skyboxDir  形如 <...>/materials/skybox
 * @param {string} [name]     天空盒名，默认 DAY_SKY_NAME
 * @param {string} [palette]  色标：'garden'（天空岛）或 'ocean'（邮轮）
 * @returns {string[]} 写出的文件路径
 */
export function ensureSkyMaterials(skyboxDir, name, palette) {
  const n = name || DAY_SKY_NAME;
  const key = palette || "garden";
  mkdirSync(skyboxDir, { recursive: true });
  const written = [];

  for (const face of FACES) {
    // 1) 贴图：逐像素按「仰角」取色
    const buf = buildVtf(SIZE, SIZE, (u, v) => {
      // 【R359 修正】八色阶梯实测证明贴图上下翻转：屏幕往下走 v 反而变小。
      // 所以这里用 1-v 采样，让"天顶深蓝"落在面片上方。
      const d = faceDirection(face, u, 1 - v);
      const len = Math.sqrt(d[0] * d[0] + d[1] * d[1] + d[2] * d[2]) || 1;
      // 立方体面上 dz/len 就是仰角的正弦值；棱边两侧天然相同，所以不留缝
      return skyColorAt(d[2] / len, key);
    });
    const vtfPath = join(skyboxDir, n + face + ".vtf");
    writeFileSync(vtfPath, buf);
    written.push(vtfPath);

    // 2) 材质：必须用 sky 着色器（UnlitGeneric 只会在天空刷面上贴出一块方块）。
    // HDR 模式下 sky 着色器要读 $hdrcompressedTexture；这里把三个槽位都指向同一张
    // BGR888 贴图，实测不报 "not a texture value"、不出现紫黑棋格。
    const vmt = [
      "sky",
      "{",
      '	$basetexture "skybox/' + n + face + '"',
      '	$hdrbasetexture "skybox/' + n + face + '"',
      '	$hdrcompressedTexture "skybox/' + n + face + '"',
      "	$nofog 1",
      // 【R361 结论】$ignorez 与 mip 链都不是接缝成因：去掉 $ignorez 后剖面逐像素不变；
      // mipmaps:false、$nomip 1 也都无效；六面涂纯色时接缝完全消失、六面调色板渐变时必然出现。
      // 说明这条 1 像素亮线是引擎天空立方体在面边界处的采样错位，材质层改不动，保留原样并记录。
      "	$ignorez 1",
      // 叠出一条 1 像素亮线（实测接缝亮度 206~229，而整张 up 面贴图峰值只有 149，
      // 说明那个像素根本没在采样贴图，是被画了两遍）。保留 z 测试后第二片会被剔除。
      "}",
      "",
    ].join("\n");
    const vmtPath = join(skyboxDir, n + face + ".vmt");
    writeFileSync(vmtPath, vmt);
    written.push(vmtPath);
  }
  return written;
}