// tool/uvcalib.mjs —— 【R530 裁定16】UV 尺度标定 VMF 生成器
//
// 目的：Source 的 uaxis/vaxis 缩放与"贴图世界尺寸"之间的换向有两种可能解释，
//   两种差 16 倍（1/0.25），一旦搞反，全图 2 万面会从"糊成一片"变成"密到起摩尔纹"。
//   **本脚本只产标定图纸，不改 vmf.mjs 的 axesFor 默认值（裁定 16 明令）。**
//
// 图纸布局（正对 +Y 拍摄）：
//   地面：3,400 × 900 u 的柏油板
//   四段墙：每段 512 宽 × 256 高 × 64 厚，材质 coord2map/facade_concrete
//           从左到右 uv = 0.25 / 0.5 / 1.0 / 2.0
//   每段墙上方 z=256..272 一条"标尺条"：128u 一格的黑白交替块（4 格 = 512u），
//           用来在照片上直接数"一块砖占几格 = 几百 u"，不靠记忆猜顺序
//   每段墙上方 z=300 放一个 infodecal 标记（四种不同贴图，顺序固定，用于照片对位）
//
// 用法：node tool/uvcalib.mjs [输出目录]
// 产物：_r530_uv_calib.vmf + _r530_uv_calib.notes.json（段位↔uv 的机器可读对照）
//
// 编译纪律（裁定 18）：本脚本只写文件，不调 vbsp；编译前必须探 Get-Process vvis,vbsp,vrad。

import { writeFileSync, mkdirSync } from "node:fs";
import { join, resolve } from "node:path";
import { VmfDoc } from "./lib/vmf.mjs";

const OUT_DIR = resolve(process.argv[2] || "D:/L4D2_Work/_r526/pending");
const W = 512;          // 每段墙宽（u）
const H = 256;          // 每段墙高（u）
const TH = 64;          // 墙厚（u）
const GAP = 88;         // 段间距（u）
const Z0 = 0;           // 墙体底
const SCALES = [0.25, 0.5, 1.0, 2.0];   // 左 → 右
const MAT = "coord2map/facade_concrete"; // 石材立面（现在 74.6% 的面吃 0.25 的正是这类）
const FLOOR_MAT = "concrete/blacktop_ext_02";
const BAR_A = "concrete/blacktop_ext_02";   // 标尺 A 色（深）
const BAR_B = "coord2map/brick";            // 标尺 B 色（亮，砖缝可数）
const DECALS = ["overlays/breakwall", "decals/blood1", "decals/dirt/dirt1", "overlays/breakwall_mirror"];

const doc = new VmfDoc({ skyname: "sky_day01_01", mapName: "_r530_uv_calib", lightmapScale: 16 });

const totalW = SCALES.length * W + (SCALES.length - 1) * GAP;
const cx = totalW / 2;

// —— 地面：一块柏油大板，保证拍摄时有落地参照与地面反射色 ——
doc.box(-400, -2200, -16, totalW + 400, 700, 0, {
  top: FLOOR_MAT, side: FLOOR_MAT, bottom: "TOOLS/TOOLSNODRAW",
});

const segs = [];
SCALES.forEach((uv, i) => {
  const x0 = i * (W + GAP);
  const x1 = x0 + W;
  // —— 墙体：竖向棱柱，四个立面都是 coord2map/facade_concrete，uv 按段位给定 ——
  //   注意：prism 的 mats.uv 会同时落到顶/底/四个侧面（vmf.mjs:181-193），
  //   本图纸只有正面（-Y 面）入镜，其余面同参数不影响判读。
  doc.prism(
    [[x0, 0], [x1, 0], [x1, TH], [x0, TH]],
    Z0, Z0 + H,
    { top: "TOOLS/TOOLSNODRAW", side: MAT, bottom: "TOOLS/TOOLSNODRAW", uv, lightmap: 16 }
  );

  // —— 标尺条：z=H..H+16，128u 一格交替材质，共 4 格 = 512u ——
  //   放在墙面正前方 (y = -4..0)，不遮挡墙面本身。
  for (let b = 0; b < 4; b++) {
    const bx0 = x0 + b * 128;
    doc.box(bx0, -4, Z0 + H, bx0 + 128, 0, Z0 + H + 16, {
      top: b % 2 === 0 ? BAR_A : BAR_B,
      side: b % 2 === 0 ? BAR_A : BAR_B,
      bottom: "TOOLS/TOOLSNODRAW",
    });
  }

  // —— 段位标记：四种贴图按固定顺序，照片上用它确认"没拍反/没裁掉一段" ——
  doc.entity("infodecal", {
    texture: DECALS[i],
    origin: `${x0 + W / 2} -2 ${Z0 + H + 64}`,
  });

  segs.push({ index: i, x0, x1, uv, label_decal: DECALS[i] });
});

// —— 固定机位：正对 +Y（yaw 90），距离 1800u，能一镜收四段 ——
doc.entity("info_player_start", {
  origin: `${cx} -1800 96`,
  angles: "0 90 0",
});

// —— 光照与雾：只求"拍得清"，不参与观感评价 ——
doc.entity("light_environment", {
  angles: "-45 30 0",
  _light: "255 250 240 300",
  _ambient: "120 128 140 80",
  _lightHDR: "-1 -1 -1 1",
  _lightscaleHDR: "1",
  _ambientHDR: "-1 -1 -1 1",
  _AmbientScaleHDR: "1",
  SunSpreadAngle: "0",
  pitch: "-45",
});
doc.entity("light", {
  origin: `${cx} -600 200`,
  _light: "255 250 240 500",
  _lightHDR: "-1 -1 -1 1",
  _lightscaleHDR: "1",
  style: "0",
});
doc.entity("env_fog_controller", {
  targetname: "fog_calib",
  fogcolor: "130 117 107", fogcolor2: "130 117 107", fogdir: "1 0 0",
  fogstart: "2000", fogend: "6000", fogmaxdensity: "0.85",
  farz: "8000", fogenable: "1", fogenable2: "1",
});

if (!doc.audit || doc.audit.dupPlanes !== 0 || doc.audit.boundsOut !== 0) {
  // 落盘前自检（与 coord2map 的裁定12 闸门同口径）：有重复平面/越界就不许输出
  console.error("BRUSH-AUDIT 失败：", JSON.stringify(doc.audit));
  process.exit(4);
}

mkdirSync(OUT_DIR, { recursive: true });
const vmfPath = join(OUT_DIR, "_r530_uv_calib.vmf");
writeFileSync(vmfPath, doc.toString(), "utf8");

const notes = {
  purpose: "R530 裁定16：UV 缩放换向标定（只定关系，不改 axesFor 默认值）",
  material: MAT,
  shot: { camera_origin: [cx, -1800, 96], angles: "0 90 0", note: "正对 +Y，一镜收四段" },
  segments: segs,
  ruler: { block_width_u: 128, blocks_per_segment: 4, z_band: [Z0 + H, Z0 + H + 16] },
  reading_procedure: [
    "1) 照片上按从左到右顺序直接对 segments（markers 用 4 种不同 decal 对位，防止拍反）",
    "2) 每段上方 4 格标尺 = 512u；数'一块石材/一块砖占几格'→ 得到该 uv 下的纹理世界尺寸",
    "3) 目标：石材一块砖 1–1.5m（= 39–59u）；命中哪一段就记下它的 uv 值",
    "4) 用命中段的 uv 反推 world_in 表：world_in = 贴图边长px / (uv 的实际含义)，两种换向都先写下来比对",
  ],
  audited: doc.audit,
};
writeFileSync(join(OUT_DIR, "_r530_uv_calib.notes.json"), JSON.stringify(notes, null, 2), "utf8");

console.log(`已写出 ${vmfPath}`);
console.log(`段位：${segs.map((s) => `#${s.index}=uv ${s.uv}`).join(" / ")}`);
console.log(`自检：solids=${doc.audit.solids} faces=${doc.audit.faces} dup=${doc.audit.dupPlanes} boundsOut=${doc.audit.boundsOut} maxCoord=${doc.audit.maxCoord}`);