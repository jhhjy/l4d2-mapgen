// tool/lib/city_sky.mjs —— 城市夜景定制天空盒（R604）
//
// 背景（为什么必须自建夜空盒）：
//   城市三图一直用官方 sky_l4d_night02_hdr，但它的“正下方”面 sky_l4d_night02_hdrdn.vtf
//   只是一张 4×4 纯色贴图 (202,205,171) 浅灰绿。城市夜景航拍机位（v592_c1 east_aerial / west_aerial）
//   俯视地图边界外时，会透过 toolsskybox 水平面看到天空盒正下方这个纯色面，被实拍成“巨大浅灰平板”。
//   之前误判为合成楼屋顶平台，换了 tower_cap 材质仍完全无效；解码官方 dn 面后才锁定真因。
//
// 最终方案（R604final，经 19 组天空实拍对比裁定）：
//   不覆盖官方 sky_l4d_night02_hdr，新建 19 字符等长名 sky_city_night2_hdr，6 面 VMT 全部
//   引用官方 pak 已有 HDR 贴图（零自建贴图，规避 HDR sky 解码/缓存风险，也不拷贝官方文件）：
//     · ft/bk/lf/rt/up 五面全部沿用官方 night02（保留橙色晚霞、云层与深蓝夜空）；
//     · 天底 dn：改引用官方 sky_l4d_c4m1_hdrup（蓝灰柔雾云层，替换官方 night02 的 4×4 纯色浅灰绿
//       dn 贴图，消除航拍边界外的浅灰平板；原 c4m4 dn 近黑会使西俯瞰后向掉到 31.8）；
//     · 全部 6 个 VMT 加 $color "1.35 1.35 1.35" 整体提亮（实测关键：1.18 仅 38.8 不达标，
//       1.35 使 12 快检站均亮 41.5–67.1，达标且留 1.5 分余量，夜景色调不变）。
//   实测淘汰记录（详见 reports/r604_city_sky.md）：
//     · dn→官方 c4m4 dn：西俯瞰后向 31.8；c2m1 dn：35.5 且饱和青；predawn02 up：浅蓝板复现；
//     · 整组 c4m4：蓝灰云但无晚霞、东俯瞰后向 32.8；整组 c4m1：米黄浑浊；
//     · 自建 128×128 同构 VTF（修正 mip 顺序后）：可正常加载有云纹，但受天空 HDR 采样影响仍偏亮蓝灰平板；
//     · 侧面换 c4m1 ft/lf 或 night02 rt：出现米黄/橙色巨大平板，淘汰。
//   本模块只写 6 个 VMT，同时落游戏 loose materials/skybox 和 <map>.assets/materials/skybox；
//   打包器会顺着 $basetexture 收集 6 张官方贴图（6 VMT + 6 VTF = 12，满足 _checkSky）。

import { mkdirSync, writeFileSync } from "node:fs";
import { join } from "node:path";

// 19 字符，与官方 sky_l4d_night02_hdr 等长；必须以 _hdr 结尾才会被天空盒扫描器认作 HDR 天空。
export const CITY_NIGHT_SKY_NAME = "sky_city_night2_hdr";

// 默认官方天空前缀：ft/bk/rt/up 全部沿用 night02
const SRC = "sky_l4d_night02_hdr";
// 逐面覆盖：仅天底 dn 用 c4m1 的 up（蓝灰柔雾云层），其余五面沿用 night02
const FACE_OVERRIDE = {
  dn: "skybox/sky_l4d_c4m1_hdrup",
};
const FACES = ["ft", "bk", "lf", "rt", "up", "dn"];
// 官方侧面贴图是 512×256 的半穹顶展开，需要把 V 方向放大 2 倍。
const SIDE_TRANSFORM = "center 0 0 scale 1 2 rotate 0 translate 0 0";

/**
 * 把城市夜空盒的 6 个 VMT 写入指定 skybox 目录（全部引用官方 HDR 贴图，不生成任何 VTF）。
 * @param {string[]} dirs 目标目录列表（游戏 loose materials/skybox、地图 .assets/materials/skybox 等）
 * @returns {string[]} 写出的文件路径
 */
export function ensureCityNightSky(dirs) {
  const written = [];
  for (const dir of dirs) {
    if (!dir) continue;
    mkdirSync(dir, { recursive: true });
    for (const face of FACES) {
      const own = CITY_NIGHT_SKY_NAME + face;
      const tex = FACE_OVERRIDE[face] || `skybox/${SRC}${face}`;
      const lines = [
        "sky",
        "{",
        `\t$basetexture "${tex}"`,
        `\t$hdrcompressedTexture "${tex}"`,
        `\t$color "1.35 1.35 1.35"`,
      ];
      if (face !== "up" && face !== "dn") {
        lines.push(`\t$basetexturetransform "${SIDE_TRANSFORM}"`);
      }
      lines.push("\t$nofog 1", "\t$ignorez 1", "}", "");
      const vmtPath = join(dir, `${own}.vmt`);
      writeFileSync(vmtPath, lines.join("\n"), "utf8");
      written.push(vmtPath);
    }
  }
  return written;
}


