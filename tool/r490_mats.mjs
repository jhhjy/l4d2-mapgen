// tool/r490_mats.mjs —— R490 自造两张材质：船壳钢板 + 海天地平渐变
//
// 为什么自造：
//   1) 现成 stock 金属（metalwall003a / metal_corrugated04a）是「竖向条纹墙板」，
//      铺到 6,640 单位长的船壳上要么读成水泥、要么读成木板，怎么调 UV 都缺「水平钢板列 + 焊接缝」。
//   2) 海天线试过 env 雾（不作用于 Water）和 Water 自带 $fogenable（整片洗色）都失败，
//      只剩几何法：在水缘内侧立一圈 UnlitGeneric 渐变墙，用一张「水色→天色」的竖版贴图
//      把 61 级的硬跳变摊成几十像素的过渡。Unlit = 不吃光照、不吃雾，颜色可控。
//
// 产物：
//   tool/generated/materials/coord2map/hull_plate.{vmt,vtf}   1024×512，白漆钢板
//   tool/generated/materials/coord2map/sea_gradient.{vmt,vtf}  4×256，竖版渐变
// 用法：node tool/r490_mats.mjs [--copy]   （--copy 直接同步到游戏 materials 目录）

import { mkdirSync, writeFileSync, copyFileSync, existsSync } from "node:fs";
import { join } from "node:path";
import { fbm, hash2, clamp01, fract } from "./lib/tga.mjs";
import { buildVtf, validateVtf } from "./lib/vtf.mjs";

const GAME = "D:\\SteamLibrary\\steamapps\\common\\Left 4 Dead 2";
const OUT = join(".", "tool", "generated", "materials", "coord2map");
const DO_COPY = process.argv.includes("--copy");

// ------------------------------------------------------------------ 船壳钢板
// 坐标约定（实测）：u 沿船长（X），v 沿船高（Z），且 v=0 对应船的**底部**（VTF 首行）。
//   → 水线脏污、锈迹写在 v≈0 附近，甲板侧的干净漆面写在 v≈1。
// 纹理 1024×512，8 条水平钢板缝（每 64 px 一条），纵向 2 道对接焊缝（每 512 px）。
function hullPlate(u, v) {
  // —— 白漆底：低频色差 + 极细噪点，避免一整块死白 ——
  const tone = fbm(u * 2.0, v * 2.0, 6, 3, 901);          // 大块明暗（不同批次漆）
  const spray = fbm(u * 26, v * 20, 40, 2, 902);          // 喷漆颗粒
  let base = 198 + (tone - 0.5) * 16 + (spray - 0.5) * 7;

  // —— 水平钢板缝：每 1/6 一条（512px/6≈85px）；缝窄、缝深随行号变化 ——
  //   【R490 二次修正】r490d 的 S1 近景读成了「水泥砌块墙」：缝 6px 太宽 + 每行亮度一致，
  //   整片读成 mortar 网格。这里把缝压到 3px，并让每一条缝的深浅按行号抖动（±18），
  //   再加「缝上沿压暗、缝下沿微微提亮」的薄板叠压感，避免等距横线的砌砖味。
  const band = fract(v * 6);
  const seamRow = Math.floor(v * 6);
  const seamDark = 118 + (hash2(seamRow, 7, 903) - 0.5) * 36;   // 每条缝深浅不同
  const isSeam = band < 0.006;
  const isLip = band > 0.006 && band < 0.03;
  if (isSeam) base = seamDark + (spray - 0.5) * 8;
  else if (isLip) base = base - 9;                          // 缝下薄阴影，读板厚而不是亮线

  // —— 纵向对接焊缝：一道（u=0），很细，只有轻微色差 ——
  const col = fract(u);
  const weld = col < 0.0025;
  if (weld) base = 168 + (hash2(Math.floor(u * 1024), Math.floor(v * 512), 904) - 0.5) * 22;

  // —— 铆钉/点焊斑：稀疏小块，破了「纯色平板」的塑料感 ——
  const dot = hash2(Math.floor(u * 340), Math.floor(v * 170), 905);

  // —— 纵向雨痕：沿 v 拉长的低频条纹，打断「等高格子」的观感 ——
  const streak = fbm(u * 34, v * 2.6, 12, 3, 908);
  const streakAmt = streak > 0.68 ? (streak - 0.68) * 34 : 0;

  // —— 水线脏污 + 锈迹：只在 v<0.18 出现，越靠底越重 ——
  const depth = clamp01((0.18 - v) / 0.18);                // 底部=1
  const rust = clamp01((fbm(u * 3.2, v * 6.0, 12, 4, 905) - 0.46) * 2.2);
  const grime = clamp01((fbm(u * 1.6, v * 3.0, 8, 3, 906) - 0.42) * 1.8);

  let r = base, g = base, b = base * 0.97;
  // 纵向雨痕：轻微压暗，只有 0.34 的幅度，避免抢缝线
  r -= streakAmt; g -= streakAmt * 0.98; b -= streakAmt * 0.92;
  if (rust > 0.45 && depth > 0.35) {
    // 锈：偏橙的褐，压在漆面下沿；锈越重越吃掉漆面亮度
    const k = clamp01((rust - 0.45) * 2.4) * depth;
    r = r * (1 - k * 0.55) + 122 * k * 0.65;
    g = g * (1 - k * 0.62) + 74 * k * 0.65;
    b = b * (1 - k * 0.70) + 48 * k * 0.65;
  }
  // 水膜脏边：整体压暗一点，做成一条虚化的「脏水线」
  const dirty = depth * (0.35 + grime * 0.65);
  r -= dirty * 26; g -= dirty * 22; b -= dirty * 14;

  // 极细划痕（沿船长方向拉长）
  const scratch = fbm(u * 1.2, v * 90, 24, 2, 907);
  if (scratch > 0.72) { const s2 = (scratch - 0.72) * 30; r -= s2; g -= s2; b -= s2; }

  if (dot > 0.995) { r += 12; g += 12; b += 11; }          // 高光小点
  return [r, g, b];
}

const VMT_HULL = `"LightmappedGeneric"
{
    "$basetexture" "coord2map/hull_plate"
    "$surfaceprop" "metal"
    // 白漆钢板：低强度窄高光 + 弱立方体反射，读「刷漆的钢」而不是「哑光水泥」
    "$phong" "1"
    "$phongexponent" "14"
    "$phongboost" "0.85"
    "$phongfresnelranges" "[0 0.45 1]"
    "$envmap" "env_cubemap"
    "$envmaptint" "[0.55 0.58 0.62]"
    "$bumpmap" ""
}
`;

// ------------------------------------------------------------------ 海天地平渐变
// 颜色直接取 S2 机位实拍（2026-12-10 R489 定版）：
//   水面紧贴地平线：RGB(61,104,108)  天空紧贴地平线：RGB(176,165,140)
// 中间用「先抬蓝、再转暖」的非线性过渡，避免直线插值出现一圈脏绿。
const C_BOT = [61, 104, 108];
const C_MID = [120, 140, 142];
const C_TOP = [184, 170, 142];

function seaGradient(u, v) {
  // 【R490 实测】v=0 这一行在引擎里落在墙的**上沿**（VTF 自下而上存图），
  //   第一次实拍 r490a 就是「上暗下亮」的倒置，海天线反而多出两条硬边（跳变 65.5）。
  //   所以这里整体翻转：t=0 给低 Z 的水色，t=1 给高 Z 的天色。
  const t = 1 - clamp01(v);
  let rgb;
  // 【R490 实测二次修正】r490c 实拍读数：墙顶只爬到 135 级（天空实测 187），
  //   说明可见带在 t≈0.64 就到头了，0.64 以上那张贴图根本没被看到。
  //   于是把「到顶」提前到 0.64，并在 0.64 以上铺平为天色 —— 墙顶与天空同色，接缝消失。
  if (t < 0.40) {
    const k = Math.pow(t / 0.40, 0.85);
    rgb = C_BOT.map((c, i) => c + (C_MID[i] - c) * k);
  } else if (t < 0.64) {
    const k = Math.pow((t - 0.40) / 0.24, 1.25);
    rgb = C_MID.map((c, i) => c + (C_TOP[i] - c) * k);
  } else {
    rgb = C_TOP.slice();
  }
  // 轻微横向抖动，避免整条带子像一块塑料片（幅度只 ±3，几乎不可见）
  const j = (hash2(Math.floor(u * 4), Math.floor(v * 256), 911) - 0.5) * 6;
  return [rgb[0] + j, rgb[1] + j, rgb[2] + j];
}

const VMT_SEA = `"UnlitGeneric"
{
    "$basetexture" "coord2map/sea_gradient"
    // Unlit：不吃光照、不吃全局雾，颜色完全按贴图给 → 才能精确对上水色和天色
    "$nolightmap" "1"
    "$vertexcolor" "0"
    "$vertexalpha" "0"
}
`;

function writeMat(name, w, h, fn, vmt) {
  const buf = buildVtf(w, h, fn, { srgb: true, mipmaps: true });
  const v = validateVtf(buf);
  if (!v.ok) throw new Error(`${name} VTF 自检失败：${v.why}`);
  writeFileSync(join(OUT, `${name}.vtf`), buf);
  writeFileSync(join(OUT, `${name}.vmt`), vmt, "utf8");
  console.log(`  ${name}: ${w}x${h} vtf=${(buf.length / 1024).toFixed(0)}KB`);
  if (DO_COPY) {
    const dst = join(GAME, "left4dead2", "materials", "coord2map");
    mkdirSync(dst, { recursive: true });
    copyFileSync(join(OUT, `${name}.vtf`), join(dst, `${name}.vtf`));
    copyFileSync(join(OUT, `${name}.vmt`), join(dst, `${name}.vmt`));
    console.log(`    → 已同步到游戏 materials/coord2map`);
  }
}

mkdirSync(OUT, { recursive: true });
writeMat("hull_plate", 1024, 512, hullPlate, VMT_HULL);
writeMat("sea_gradient", 4, 256, seaGradient, VMT_SEA);
console.log("完成。");
