// tool/uvcalib.mjs —— 【R530 裁定16】UV 尺度标定 VMF 生成器（第 2 版：判读失败后重做）
//
// 目的：Source 的 uaxis/vaxis 缩放与"贴图世界尺寸"之间的换向有两种可能解释，
//   两种在 s=0.25 与 s=2.0 上相差 16 倍，一旦搞反，全图 2 万面会从"糊成一片"变成"密到起摩尔纹"。
//   **本脚本只产标定图纸，不改 vmf.mjs 的 axesFor 默认值（裁定 16 明令）。**
//
// ── 第 1 版为什么判读不了（用户逐条指出，本版全部重做）──────────────
//   ① 材质选错：coord2map/facade_concrete 本身没有可辨识的规律纹理，近距离就是浅灰一片，
//      四档 scale 在照片上没有任何差别 → 本版换 coord2map/brick（砖缝是等距硬边，差 2 倍就一眼看出）
//   ② 机位不对：只入三段、只占画面下三分之一 → 本版按 fov 75 反算距离（见 FILL 表），
//      让四段占满画面宽度 93%；且相机放在墙面竖直中线上，pitch 恒为 0（不再赌 pitch 符号）
//   ③ 缺天光：黑虚空 + 一大团过曝白斑 → 本版把场景做成**密封房间 + 天空盒顶**（不再看到虚空），
//      去掉原来那个 500 亮度的点光（白斑就是它打出来的），改成"强环境光 + 弱直射"的平光
//   ④ 判读没硬指标 → 本版在 notes 里给出两套假设的**逐段预测值**（重复次数/世界尺寸），
//      并要求实测比值与预测偏差 >20% 就判"换向搞反"，直接翻公式
//
// ── 图纸布局 ────────────────────────────────────────────────────────
//   密封房间：内空 3,832 × 3,300 × 1,100 u，顶面 TOOLS/TOOLSSKYBOX（有天空、无虚空、不漏）
//   四段墙：每段 512 宽 × 512 高 × 64 厚，材质 coord2map/brick
//           从左到右 uv = 0.25 / 0.5 / 1.0 / 2.0（段间留 128u 空气缝，缝也是 128 的整数倍所以不干扰计数）
//   标尺：每段墙正上方 z=512+16 处一条 512×24 的砖色背条 + 5 根深色翅片（黑top）：
//           左端 64u 宽（**左端加粗 = 照片左右方向的唯一锚点**）、128/256/384 处各 8u、右端 16u
//   机位：pvc 两枚（同一位置、两种 angles 编码，用来同时消掉"pitch/yaw 字段顺序"这个不确定性）
//         + info_player_start 兜底（玩家视角 fov 默认 90，同样一镜收全四段）
//
// 用法：node tool/uvcalib.mjs [输出目录]
// 产物：_r530_uv_calib.vmf + _r530_uv_calib.notes.json（段位↔uv、两套假设的预测值、判读与决策规则）
//
// 编译纪律（裁定 18）：本脚本只写文件，不调 vbsp；编译前必须探 Get-Process vvis,vbsp,vrad。

import { writeFileSync, mkdirSync } from "node:fs";
import { join, resolve } from "node:path";
import { VmfDoc } from "./lib/vmf.mjs";

const OUT_DIR = resolve(process.argv[2] || "D:/L4D2_Work/_r526/pending");

// ── 测试墙几何 ──────────────────────────────────────────────────────
const W = 512;            // 每段墙宽（u）—— 同时是水平硬标尺：512 = 4 × 128
const H = 512;            // 每段墙高（u）—— 512 是 256 与 64 的公倍数，两套假设的竖直重复都能整除
const TH = 64;            // 墙厚（u）
const GAP = 128;          // 段间距（u）—— 取 128 的整数倍，缝隙本身也能当一格读
const SCALES = [0.25, 0.5, 1.0, 2.0];   // 左 → 右
const MAT = "coord2map/brick";          // 【重做要点①】砖缝等距硬边，四档 scale 下砖块尺寸成倍差异
const DARK = "concrete/blacktop_ext_02"; // 标尺翅片 / 地面（工程里已知可用、深色）
const SHELL = "coord2map/facade_concrete"; // 房间外壳（只是背景，不参与判读）
const SKY = "TOOLS/TOOLSSKYBOX";
const NODRAW = "TOOLS/TOOLSNODRAW";

const totalW = SCALES.length * W + (SCALES.length - 1) * GAP;   // 2,432
const cx = totalW / 2;                                          // 1,216

// 贴图像素尺寸（从 brick.vtf 头读出：VTF 7.4，width=256，height=64）
// 这个数是判读的关键：两套假设的绝对值差就是由它决定的。
const TEX_PX = [256, 64];

// ── 构图反算（见 notes.json 的 fill_math，全部是三角公式，不是猜）──────
// fov 是**水平**视场角；画面宽度覆盖 = 2 × 距离 × tan(fov/2)
const PVC_FOV = 75;
const PVC_D = 1700;   // 四段占 93.2%（1,400u 只能装 2,148u → 装不下 2,432u，会切掉两端）
const SPAWN_D = 1352; // 玩家视角 fov 90：四段正好占 90.0%

const doc = new VmfDoc({ skyname: "sky_day01_01", mapName: "_r530_uv_calib", lightmapScale: 16 });

// ── 房间外壳：密封 + 天空盒顶 ──────────────────────────────────────
// 为什么要密封：上一版没有房间，画面里是黑虚空（天空盒没挂在可视面上），
// 而且 vbsp 对漏图会做 leak 处理，光照也会失效 —— 一半黑一半烧就是这么来的。
const RX0 = -700, RX1 = totalW + 700;    // -700 .. 3,132
const RY0 = -2400, RY1 = 900;
const RZ = 1100;

// 地面（-16..0，柏油）
doc.box(RX0, RY0, -16, RX1, RY1, 0, { top: DARK, side: DARK, bottom: NODRAW });
// 天花板（1,100..1,116）：**底面**是天空盒材质 → 头顶有天空、房间又不漏
doc.box(RX0, RY0, RZ, RX1, RY1, RZ + 16, { top: NODRAW, side: NODRAW, bottom: SKY });
// 四面外墙（都是实心壳，只当背景；相机永不会看到外面）
doc.box(RX0, RY1 - 100, 0, RX1, RY1, RZ, { top: NODRAW, side: SHELL, bottom: NODRAW });      // 后（+Y）
doc.box(RX0, RY0, 0, RX1, RY0 + 100, RZ, { top: NODRAW, side: SHELL, bottom: NODRAW });      // 前（-Y，相机背后）
doc.box(RX0, RY0, 0, RX0 + 100, RY1, RZ, { top: NODRAW, side: SHELL, bottom: NODRAW });      // 左（-X）
doc.box(RX1 - 100, RY0, 0, RX1, RY1, RZ, { top: NODRAW, side: SHELL, bottom: NODRAW });      // 右（+X）

const segs = [];
SCALES.forEach((uv, i) => {
  const x0 = i * (W + GAP);
  const x1 = x0 + W;
  // ── 墙体：竖向棱柱，四个立面都是 brick，uv 按段位给定 ──
  //   只有正面（法线 -Y，朝相机）入镜；顶面/底面涂 nodraw 免得干扰读数。
  doc.prism(
    [[x0, 0], [x1, 0], [x1, TH], [x0, TH]],
    0, H,
    { top: NODRAW, side: MAT, bottom: NODRAW, uv, lightmap: 16 }
  );

  // ── 标尺：墙顶立 4 根深色桩，128u 一根，桩宽 120u（留 8u 缝），缝隙本身就是分界线 ──
  //   为什么用"桩 + 缝"而不是"连续条 + 翅片"：翅片贴在条的前立面上会和条共面（y=0 重合），
  //   共面在不同笔刷之间虽然 vbsp 能处理，但会在标定图上引入闪烁/接缝伪影，污染读数。
  //   桩的下底面压在墙顶（z=512）上，是标准的"叠放"接触，不共面、不穿插。
  //   左端第一根桩加高（56u vs 24u）= 照片左右方向的唯一锚点，纯几何、不依赖贴图或 decal。
  for (let b = 0; b < 4; b++) {
    const bx = x0 + b * 128;
    const bz1 = b === 0 ? H + 56 : H + 24;   // 左端锚点加高
    doc.box(bx, 0, H, bx + 120, TH, bz1, {
      top: DARK, side: DARK, bottom: DARK,
    });
  }

  segs.push({
    index: i,
    x_range: [x0, x1],
    uv,
    // 两套假设下"这块 512u 墙上横向能看到几个完整重复"，判读时直接数这个数
    repeats_across_wall: {
      H_A_px_times_s: +(W / (TEX_PX[0] * uv)).toFixed(3),
      H_B_px_div_s: +(W / (TEX_PX[0] / uv)).toFixed(3),
    },
  });
});

// ── 机位 ────────────────────────────────────────────────────────────
// 相机放在墙面竖直中线（z = H/2 = 256），pitch 恒 0 —— 这样"pitch 符号"这个变量直接被消掉，
// 即使字段顺序读错，最坏情况是朝向变成"正对另一面墙"，而不是"看地板/看天花板"。
doc.entity("info_player_start", {
  origin: `${cx} -${SPAWN_D} 192`,   // 眼高 +64 ≈ 256 = 墙面中线
  angles: "0 90 0",                   // 标准 (pitch yaw roll)，玩家出生点没有歧义
});

// 两枚 pvc：同一个位置，两种 angles 字段顺序编码。
//   引擎线实测过 "0 245 0" 出来的是近乎垂直向下 —— 说明 pvc 的 angles 可能按 (yaw pitch roll) 读，
//   所以这里同时放两份：一份按 (pitch yaw roll) 写、一份按 (yaw pitch roll) 写。
//   拍两张，哪张"水平正对四段墙"就用哪张，另一张同时把字段顺序也定了。
doc.entity("point_viewcontrol_multiplayer", {
  targetname: "pvc_CAM_A",
  origin: `${cx} -${PVC_D} ${H / 2}`,
  angles: `0 90 0`,        // 按 (pitch=0, yaw=90) 解释 → 水平朝 +Y
  fov: String(PVC_FOV),
  spawnflags: "2",
});
doc.entity("point_viewcontrol_multiplayer", {
  targetname: "pvc_CAM_B",
  origin: `${cx} -${PVC_D} ${H / 2}`,
  angles: `90 0 0`,        // 按 (yaw=90, pitch=0) 解释 → 水平朝 +Y
  fov: String(PVC_FOV),
  spawnflags: "2",
});

// 自拍驱动链：45s 上 A 机位（配合 r526_shoot2.ps1 的 t0+51 快门），57s 换 B 机位（t0+63）
doc.entity("logic_auto", { origin: "0 0 0" }, [
  ["OnMapSpawn", "pvc_CAM_A", "Enable", "", 45.0, "-1"],
  ["OnMapSpawn", "pvc_CAM_B", "Enable", "", 57.0, "-1"],
]);

// ── 光照：强环境光 + 弱直射（平光，专为"读纹理尺度"服务，不追求观感）──
// 太阳方位 yaw 270 = 从 -Y 侧照过来，正好打在相机的这一侧立面（法线 -Y）上；
// 上一版那个 500 亮度的点光（origin 在相机背后）就是照片上那团过曝白斑，本版已删除。
doc.entity("light_environment", {
  angles: "-45 270 0",
  _light: "255 246 230 90",
  _ambient: "180 186 196 110",
  _lightHDR: "-1 -1 -1 1",
  _lightscaleHDR: "1",
  _ambientHDR: "-1 -1 -1 1",
  _AmbientScaleHDR: "1",
  SunSpreadAngle: "0",
  pitch: "-45",
});

// ── 雾：按裁定要求把 farz 压到 4,000u，并直接关掉雾（标定图不需要雾参与）──
doc.entity("env_fog_controller", {
  targetname: "fog_calib",
  fogcolor: "130 117 107", fogcolor2: "130 117 107", fogdir: "1 0 0",
  fogstart: "2000", fogend: "3800", fogmaxdensity: "0.85",
  farz: "4000", fogenable: "0", fogenable2: "0",
});

// ── 落盘前自检（与裁定12 同口径）：有重复平面/越界就不许输出 ──
if (!doc.audit || doc.audit.dupPlanes !== 0 || doc.audit.boundsOut !== 0) {
  console.error("BRUSH-AUDIT 失败：", JSON.stringify(doc.audit));
  process.exit(4);
}

mkdirSync(OUT_DIR, { recursive: true });
const vmfPath = join(OUT_DIR, "_r530_uv_calib.vmf");
writeFileSync(vmfPath, doc.toString(), "utf8");

// ── 两套假设的逐段预测（判读时"对着表念"，而不是凭感觉）──────────────
const hypot = (mode) => SCALES.map((uv) => {
  const rw = mode === "A" ? TEX_PX[0] * uv : TEX_PX[0] / uv;   // 横向一个重复的世界宽度（u）
  const rh = mode === "B" ? TEX_PX[1] / uv : TEX_PX[1] * uv;   // 纵向
  return {
    uv,
    repeat_u: [+rw.toFixed(1), +rh.toFixed(1)],
    repeats_across_512u_wall: +(W / rw).toFixed(3),
    repeat_m: [+(rw * 0.0254).toFixed(2), +(rh * 0.0254).toFixed(2)],
  };
});

const pvcCovered = 2 * PVC_D * Math.tan((PVC_FOV / 2) * Math.PI / 180);
const spawnCovered = 2 * SPAWN_D * Math.tan(45 * Math.PI / 180);

const notes = {
  revision: "R530-r2 —— 第 1 版判读失败后重做（换材质 / 改机位 / 加天光密封 / 加硬指标）",
  purpose: "R530 裁定16：UV 缩放换向标定（只定关系，不改 axesFor 默认值）",

  why_prev_failed: [
    "材质 coord2map/facade_concrete 无可辨识规律纹理 → 四档 scale 在图上无差别；本版换 coord2map/brick",
    "机位只入三段、只占画面下三分之一；本版按 fov 反算距离，四段占 93%，相机在墙面中线 pitch=0",
    "无天光/黑虚空 + 点光过曝白斑；本版密封房间 + 天空盒顶 + 强环境光，删掉点光",
    "判读只靠肉眼；本版给出两套假设的逐段预测值 + 20% 容差的决策规则",
  ],

  texture: {
    material: MAT,
    px: TEX_PX,
    evidence: "D:\\L4D2_Work\\repo\\materials\\coord2map\\brick.vtf 头：VTF 7.4 / headerSize 104 / width 256 / height 64",
    note: "贴图是 256×64（4:1 的墙带纹理），不是正方形 —— 判读时横纵要分开算",
  },

  geometry: {
    wall_w: W, wall_h: H, wall_th: TH, gap: GAP,
    total_w: totalW, center_x: cx,
    room_inner: { x: [RX0, RX1], y: [RY0, RY1], z: [0, RZ] },
    ceiling: "底面 TOOLS/TOOLSSKYBOX（有天空、无虚空、vbsp 不漏）",
  },

  cameras: {
    pvc_CAM_A: { origin: [cx, -PVC_D, H / 2], angles: "0 90 0", encoding: "按 (pitch yaw roll) 解释 = 水平朝 +Y", fov: PVC_FOV, enable_at_s: 45.0 },
    pvc_CAM_B: { origin: [cx, -PVC_D, H / 2], angles: "90 0 0", encoding: "按 (yaw pitch roll) 解释 = 水平朝 +Y", fov: PVC_FOV, enable_at_s: 57.0 },
    spawn: { origin: [cx, -SPAWN_D, 192], angles: "0 90 0", fov: "引擎默认 90（出生点无字段顺序歧义，兜底用）" },
    shot_plan: "用 r526_shoot2.ps1 -CamCount 2 -CamStep 12 拍一张启动拿两张：t0+51 = CAM_A（pitch-先）、t0+63 = CAM_B（yaw-先）。哪张水平正对四段墙就用哪张，同时把 angles 字段顺序也定死。若用 shoot_singles.ps1（t0+63 单张），拿到的是 CAM_B。",
  },

  fill_math: {
    pvc: {
      distance_u: PVC_D, fov_deg: PVC_FOV,
      covered_width_u: +pvcCovered.toFixed(0),
      fill_of_frame: +(totalW / pvcCovered).toFixed(3),
      px_per_u: +(1707 / pvcCovered).toFixed(3),
      wall_512u_in_px: +((1707 / pvcCovered) * W).toFixed(0),
      note: "用户建议的 1,400u 在 fov75 下只能装 2,148u，装不下 2,432u（会切掉两端）→ 故取 1,700u",
    },
    spawn: {
      distance_u: SPAWN_D, fov_deg: 90,
      covered_width_u: +spawnCovered.toFixed(0),
      fill_of_frame: +(totalW / spawnCovered).toFixed(3),
    },
  },

  ruler: {
    design: "墙顶立 4 根深色桩（concrete/blacktop_ext_02），128u 一根，桩宽 120u、留 8u 缝 —— 缝隙就是分界线",
    pile_z: "z = 512..536（左端锚点桩 512..568）",
    left_anchor: "每段左端第一根桩加高 32u（56u vs 24u）—— 照片上'高的那根'就是 uv=0.25 那一侧，左右不会读反；纯几何锚点，不依赖贴图/decal（decal 投影不一定落到支持 decal 的面上）",
    why_not_fins: "第 1 版设想的'连续条 + 贴面翅片'会让翅片背立面与条前立面共面（y=0 重合），在标定图上引入接缝伪影；改成'桩 + 缝'后只有标准叠放接触",
    primary_reference: "段宽 512u 本身 = 4 × 128u，是比标尺更硬的水平基准：直接数'一个重复占多少个 128u 格'",
  },

  hypotheses: {
    H_A: {
      formula: "一个重复的世界尺寸 = 贴图 px × scale（Hammer 常见说法：scale 是'每 texel 多少 u'）",
      table: hypot("A"),
    },
    H_B: {
      formula: "一个重复的世界尺寸 = 贴图 px / scale（scale 是'每个 u 多少次重复'的倒数）",
      table: hypot("B"),
    },
    agreement_point: "s=1.0 时两套假设完全相同（256×64u）—— 这正是历史上 coord2map/brick 全 1.0 时'砖缝正常'的那一段，不能用来区分",
  },

  prior_evidence: {
    statement: "8 机位照片里 CAM_04 那面墙（facade_concrete，uv 0.25）的石材纹理被拉伸到覆盖 6–8 米。",
    inference: "facade_concrete.vtf 与 brick.vtf 同为 256×64。若按 H_B，uv 0.25 的一个重复 = 1,024×256u = 26.0×6.5m，竖直 6.5m 与照片里'6–8 米'吻合；若按 H_A，则为 64×16u = 1.6×0.4m，是很密的细纹，不会读成'糊成一片'。",
    caveat: "这只是先验推断，不是判据 —— 只有实拍能定。若实拍结论反过来，说明'糊'另有原因（例如某些面的 uaxis 退化成非单位向量），要另外查。",
  },

  reading_procedure: [
    "1) 先在照片上找每段左端的 64u 粗翅片：粗翅片在左 = 本图纸左右顺序未镜像；若在右，先镜像再读",
    "2) 每段墙宽 = 512u = 4 个 128u 格（用翅片数格确认标尺与墙对齐）",
    "3) 数'横向能看到几个完整的砖缝重复'：H_A 应为 8 / 4 / 2 / 1（从左到右），H_B 应为 0.5 / 1 / 2 / 4",
    "   0.5 的意思是整面 512u 墙只看到半个贴图（说明被放大了 4 倍），这也是最容易一眼认出的极端值",
    "4) 竖直方向再复核一次：H_A 的竖直重复 = 64×s（16/32/64/128u），H_B = 64/s（256/128/64/32u）",
    "5) 逐段把实测值与两套假设的表对比；**任一段偏差 >20% 就判'换向搞反'，翻公式重算**",
    "6) 结论只取'哪一套假设成立'这一条，再据此反推 world_in 表：world_in(m) = px / 目标重复尺寸(u) ... 或 × ，按成立的假设写",
  ],

  decision_rule: {
    match_H_A: "从左到右重复次数变多（8→1 是变少，故 H_A 实际是左侧密、右侧疏）",
    match_H_B: "从左到右重复次数变多（0.5→4，左侧极疏、右侧密）",
    tolerance: "0.20（任一段偏离该假设预测值超过 20% 判不成立）",
    if_neither: "两套都对不上 → 不是 scale 换向问题，回去查 axesFor 生成的 uaxis 是否为非单位向量（归一化缺失），以及 14 处 uv 魔法数是否落到了别的材质上",
  },

  after_calibration: [
    "按成立的假设，把每种材质的 uv 从'魔法数'改成'由目标世界尺寸反算'：s = 目标重复u / px（H_A）或 s = px / 目标重复u（H_B）",
    "materials_index.json 需要补 px 字段（裁定16 已点名：现在只有 coverage/rules/categories/coord2map/project_owned/aliases 六个顶层键，没有像素尺寸）",
    "改动落点：vmf.mjs:22 axesFor 默认值、:39、:148 side()、:152；coord2map.mjs 14 处 uv: 魔法数（L7371/7418/7478/7508/7519/7564/7664/7665/7672/7673/7703/7762/7771）",
    "改完全图必须重跑 gate（mat_dominant / mat_top3 / repeat_share 三项会直接反映尺度是否均匀）",
  ],

  segments: segs,
  audited: doc.audit,
};

writeFileSync(join(OUT_DIR, "_r530_uv_calib.notes.json"), JSON.stringify(notes, null, 2), "utf8");

console.log(`已写出 ${vmfPath}`);
console.log(`段位：${segs.map((s) => `#${s.index}=uv ${s.uv} @x[${s.x_range.join(",")}]`).join(" / ")}`);
console.log(`自检：solids=${doc.audit.solids} faces=${doc.audit.faces} dup=${doc.audit.dupPlanes} boundsOut=${doc.audit.boundsOut} maxCoord=${doc.audit.maxCoord}`);
console.log(`构图：pvc d=${PVC_D} fov=${PVC_FOV} → 覆盖 ${pvcCovered.toFixed(0)}u，装 ${totalW}u = ${(totalW / pvcCovered * 100).toFixed(1)}%`);