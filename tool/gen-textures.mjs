// tool/gen-textures.mjs —— 自动生成缺失的贴图（程序化），并用游戏自带 vtex.exe 编译成 VTF
//
// 设计目标（对应需求）：
//   1) 缺什么就生成什么：中式瓷砖外墙/水泥墙/灰泥墙/卷帘门/玻璃窗/人行道砖/沥青/草地/屋顶；
//   2) 体积可控：默认 256×256（可 --size 128 更小），VTF 由 vtex 编译，总量几 MB；
//   3) 省内存：逐像素写入后立刻写盘，不在内存里囤多张图；已存在且未过期则跳过。
//
// 产物：
//   tool/generated/materials/coord2map/<名字>.vmt + .vtf
//   材质名（VMF 里引用）：coord2map/<名字>
//
// 用法：
//   node tool/gen-textures.mjs                # 生成默认一套（256）
//   node tool/gen-textures.mjs --size 128     # 更省
//   node tool/gen-textures.mjs --list         # 只列出已有

import { existsSync, mkdirSync, readdirSync, readFileSync, statSync, writeFileSync } from "node:fs";
import { join, dirname, resolve } from "node:path";
import { execFileSync } from "node:child_process";
import { fbm, hash2, clamp01, lerp, fract } from "./lib/tga.mjs";
import { buildVtf, validateVtf } from "./lib/vtf.mjs";

const args = process.argv.slice(2);
const opt = (n, d) => { const i = args.indexOf(n); return i >= 0 ? args[i + 1] : d; };
const flag = (n) => args.includes(n);

const GAME = opt("--game", "D:\\SteamLibrary\\steamapps\\common\\Left 4 Dead 2");
const SIZE = Math.max(64, Math.min(512, Number(opt("--size", 256)) | 0));
const ROOT = process.env.COORD2MAP_ROOT || ".";
const MATROOT = join(ROOT, "tool", "generated", "materials");
const PREFIX = "coord2map";
const OUTDIR = join(MATROOT, PREFIX);

// ---------------------------------------------------------------- 纹理定义（全可平铺）
// 每个函数返回 (u,v) → [r,g,b]（0-255）
const TEX = {
  // —— R475 四类补齐材质（布/湿甲板/黄黑警示/锈蚀金属）——
  // 织物（客舱软包墙）：经纬交叉的细密纹路 + 织点高光 + 轻微污渍，避免「一张纯色板」
  fabric_cloth(u, v) {
    // 经纬两个方向的周期不同 → 出织布感，而不是棋盘格
    const wx = fract(u * 48) < 0.5 ? 1 : 0.82;
    const wy = fract(v * 40) < 0.5 ? 1 : 0.86;
    const weave = (wx + wy) * 0.5;
    const n = fbm(u, v, 10, 3, 471);     // 大尺度污渍/褪色
    const fine = fbm(u * 8, v * 8, 24, 2, 472); // 纤维起毛
    // 深橄榄灰的舱内织物色，亮度压在 70~110，避免抢戏
    const base = 66 + n * 26 + fine * 10;
    const r = base * 0.98 * weave;
    const g = base * 1.02 * weave;
    const b = base * 0.92 * weave;
    return [r, g, b];
  },
  // 湿甲板（露天木质铺板被海水打湿）：深色木纹 + 水膜反光斑（靠 VMT 的 phong/envmap 出力）
  // 【R492】重写：上一版只抬亮度，木纹是「沿 v 的一条条通缝 + 拉长噪声」，
  //   提亮后容易读成「浅灰水泥板」。这一版从结构上做木：
  //   ① 板缝错缝（每块板的端缝位置按板号错开），像真甲板那样一块压一块；
  //   ② 每块板自带 ±12% 的深浅差（同一种木头也有色差）；
  //   ③ 木纹沿板长方向拉得更长、对比更强，提亮后仍能看出是木纤维；
  //   ④ 底色抬到 50、并把暖色比例拉开（0.64/0.545/0.455），抬亮同时不丢木色。
  deck_wet(u, v) {
    const PIECE = 10;                          // 沿 v 铺 10 块板
    const pIdx = Math.floor(v * PIECE);        // 板号
    const pv = fract(v * PIECE);               // 板内纵向位置 0..1
    // ① 错缝：每块板沿 u 方向平移一个伪随机量，端缝就不会连成一条直线
    const shift = hash2(pIdx * 7.3, 3.1, 483);
    const pu = fract(u * 3 + shift);           // 每块板沿 u 有 3 段
    const endSeam = pu < 0.012;                // 板端缝（短、只在板内）
    const longSeam = pv < 0.035;               // 板与板之间的长缝
    const seam = longSeam ? 0.30 : (endSeam ? 0.40 : 1.0);
    // ② 每块板的深浅差：同一片甲板不可能一个色
    const tone = 0.88 + hash2(pIdx * 3.7, 11.2, 484) * 0.24;
    // ③ 木纹：沿 u 拉得很长（×34），纵向只铺 22 层，出「长纤维」而不是麻点
    const grain = fbm(u * 34, v * 22, 16, 3, 481);
    // 水膜：低频斑块，决定哪里更亮（配合 $phong 出湿光）
    const wet = fbm(u, v, 6, 4, 482);
    const wetMask = wet > 0.52 ? 1.0 : 0.72;   // 【R491】干斑下限 0.62→0.72（甲板整体抬约 8%，不丢湿光对比）
    const base = (50 + grain * 38) * seam * tone;   // 【R492】41→50，并乘上每块板的 tone
    // ④ 暖色比例拉开：抬亮后仍读作「湿柚木」，不往灰走
    const r = base * 0.64 * wetMask;
    const g = base * 0.545 * wetMask;
    const b = base * 0.455 * wetMask;
    return [r, g, b];
  },
  // 黄黑警示涂装（45° 斜条，边缘啃咬 + 划痕），用于舱口围沿与舷梯端头
  hazard_stripe(u, v) {
    // 45° 斜条：用 (u+v) 的周期，条宽取 1/6
    const t = fract((u + v) * 6);
    const yellow = t < 0.5;
    const wear = fbm(u, v, 20, 3, 491);      // 磨损：噪声高处在漆面上留金属底色
    const scratch = fbm(u * 12, v * 12, 40, 2, 492);
    if (yellow) {
      // 工业黄：偏暖的 214,168,38，磨损处掉到灰金属
      const k = wear > 0.62 ? 0.72 : 1.0;
      return [214 * k - scratch * 10, 168 * k - scratch * 8, 38 * k + scratch * 6];
    }
    // 黑条：#121212，带一点灰反光，别做成纯黑（纯黑在 lightmap 里是死区）
    const k = 18 + wear * 22;
    return [k, k * 1.02, k * 1.08];
  },
  // 锈蚀金属（货舱舱壁）：灰钢底 + 橙锈斑 + 起皮坑，锈色只占 40% 面积避免整面发橙
  rust_metal(u, v) {
    // 竖向钢板接缝
    const seam = fract(u * 6) < 0.02 ? 0.4 : 1.0;
    const plate = fbm(u, v, 14, 3, 501);     // 钢板本身的明暗
    const rust = fbm(u * 2, v * 2, 8, 5, 502); // 大块锈斑
    const pit = fbm(u * 10, v * 10, 30, 2, 503); // 锈坑颗粒
    const steel = (72 + plate * 40) * seam;
    if (rust > 0.56) {
      // 锈色：偏橙褐，亮度随 pit 起伏
      const k = 0.75 + pit * 0.5;
      return [(96 + rust * 60) * k, (58 + rust * 30) * k, (34 + rust * 16) * k];
    }
    return [steel * 0.94, steel * 0.97, steel * 1.02];
  },

  // 中式建筑瓷砖外墙（米白瓷砖 + 灰缝 + 雨痕）
  facade_tile(u, v) {
    const tile = 1 / 8;
    const tu = fract(u / tile), tv = fract(v / tile);
    const grout = tu < 0.06 || tv < 0.06;
    const n = fbm(u, v, 16, 3, 11);
    const streak = clamp01((fbm(u * 4, v * 0.25, 8, 2, 23) - 0.45) * 2.2);
    let base = grout ? 168 : 214 + n * 26;
    base -= streak * 42;
    return [base, base * 0.985, base * 0.95];
  },
  // 水泥墙（灰 + 竖向雨痕）
  // 灰泥墙（R541-1 重做：压 albedo，专治"被太阳打穿的浅墙"）
  // 【为什么改】旧版 b = 150 + n*34 - streak*34，实测 mean 159.34、std 9.75 —— 又亮又平，
  //   在 `_light` 450 的直射下整面削顶（实拍 D1_01_右 33%、D1_01_下 37% 过曝）。
  //   全局压光会把 D3_01_前 从 51.4 压到 ~34（踩 mean<40 红线），所以只能切 albedo。
  // 【目标】mean 118±5、std ≥ 20：靠"补丁块"（硬边）+ 雨痕 + 底噪三档拉开直方图，
  //   而不是把整张图整体调暗（整体调暗只会让 std 一起变小）。
  facade_concrete(u, v) {
    // ① 大尺度斑驳（有机形状，非网格）：用低倍频 fbm 拉开明暗
    const n1 = fbm(u * 1.5, v * 1.5, 8, 3, 31);
    let b = 131 + (n1 - 0.5) * 70;
    // ② 补丁/脱落斑：噪声阈值切出来的**不规则形状**（轴线对齐的格子会看出拼块感，已弃用）
    const p = fbm(u * 2.2, v * 2.2, 10, 2, 61);
    if (p > 0.55) b -= 58;
    // ③ 竖向雨痕（返碱/水渍），越往下越淡
    const streak = clamp01((fbm(u * 9, v * 0.35, 12, 3, 41) - 0.45) * 2.6);
    b -= streak * 38;
    // ④ 底部积尘（慢变），把直方图再拉开一档
    b -= clamp01((v - 0.55) / 0.45) * 22;
    // ⑤ 细颗粒
    b += (hash2(Math.floor(u * SIZE), Math.floor(v * SIZE), 1307) - 0.5) * 18;
    b = Math.max(56, Math.min(176, b));
    return [b * 1.0, b * 1.0, b * 0.99];
  },
  // 旧灰泥墙（暖灰 + 脱落斑块）
  facade_plaster(u, v) {
    const n = fbm(u, v, 12, 4, 51);
    const patch = fbm(u * 2, v * 2, 10, 3, 61);
    let b = 176 + n * 30;
    if (patch > 0.62) b -= 26;
    return [b * 1.02, b * 0.99, b * 0.93];
  },
  // 商铺卷帘门（横向条纹 + 色带）
  shopfront(u, v) {
    const lines = fract(v * 28) < 0.5 ? 1 : 0;
    const band = v > 0.72 && v < 0.86;
    const n = fbm(u, v, 20, 3, 71) * 14;
    if (band) return [150 + n, 62 + n, 55 + n];          // 红色招牌带
    const b = (lines ? 186 : 158) + n;
    return [b * 0.98, b * 0.98, b * 1.0];
  },
  // 玻璃窗（深色反光 + 窗框）
  window_glass(u, v) {
    const frame = u < 0.06 || v < 0.06 || u > 0.94 || v > 0.94 || Math.abs(u - 0.5) < 0.02 || Math.abs(v - 0.5) < 0.02;
    const refl = clamp01(0.55 + 0.45 * Math.sin((u + v) * 3.14159));
    if (frame) return [92, 92, 96];
    return [28 + refl * 36, 40 + refl * 44, 52 + refl * 52];
  },
  // 人行道地砖（暗红/灰方砖）
  sidewalk_tile(u, v) {
    const t = 1 / 6;
    const tu = fract(u / t), tv = fract(v / t);
    const grout = tu < 0.05 || tv < 0.05;
    const checker = (Math.floor(u / t) + Math.floor(v / t)) % 2 === 0;
    const n = fbm(u, v, 18, 3, 81);
    if (grout) return [96, 94, 92];
    const base = checker ? [138, 96, 84] : [150, 146, 140];
    return [base[0] + n * 18, base[1] + n * 16, base[2] + n * 16];
  },
  // 沥青路面（深灰 + 裂缝 + 颗粒）
  asphalt(u, v) {
    const n = fbm(u, v, 32, 4, 91);
    const grain = hash2(Math.floor(u * SIZE), Math.floor(v * SIZE), 7) * 16;
    let b = 62 + n * 26 + grain;
    const crack = fbm(u * 3, v * 3, 24, 2, 101);
    if (crack > 0.72) b -= 22;
    return [b, b, b * 1.02];
  },
  // 草地（黄绿 + 斑驳）
  grass(u, v) {
    const n = fbm(u, v, 20, 4, 111);
    const n2 = fbm(u * 6, v * 6, 30, 2, 121);
    const r = 62 + n * 34 + n2 * 18;
    const g = 92 + n * 46 + n2 * 22;
    const b = 44 + n * 22;
    return [r, g, b];
  },
  // 屋顶瓦（R540-1 重做）
  // 【为什么重做】旧版只是 `fract(v*16) < 0.5` 的明暗横条：实测 mean 78.2、全图 std 4.5、
  //   行均值 std 3.87 / 列均值 std 0.29、自相关首峰 12px —— 那是一张接近纯色的横纹板，
  //   在实拍里呈现为"瓦楞纸"。铺得再密（改 scale）也只是细一点的瓦楞纸，所以改贴图本身。
  // 【尺度】512px 铺满一块图 = 512 / 0.8(scale) = 640u ≈ 6.4m；取 16 排行 → 每排 40u ≈ 0.4m，
  //   每行 16 片 → 每片 40u ≈ 0.4m，符合常见屋瓦的真实尺度（一排 0.4–0.5m）。
  // 【结构】错缝（奇偶行半片错开）+ 每片瓦亮度独立抖动 70–95 + 瓦缝压暗 + 行间 2–3px 硬阴影，
  //   目标是全图 std 落在 25–35（旧版 4.5），平均亮度仍 75–90。
  roof(u, v) {
    const ROWS = 32, COLS = 32;
    const rv = v * ROWS;
    const row = Math.floor(rv);
    const fy = rv - row;                       // 行内纵向位置 0..1
    const stagger = (row & 1) ? 0.5 : 0;       // 奇偶行错开半片 = 错缝
    const ru = u * COLS + stagger;
    const col = Math.floor(ru);
    const fx = ru - col;                       // 行内横向位置 0..1

    // 每片瓦的独立亮度：70–95（哈希驱动，随图确定，不引入随机性）
    let b = 70 + hash2(col, row, 1301) * 25;
    // 每排整体的轻微明暗差，避免整幅图过于平整
    b *= 0.86 + hash2(row, 7, 1302) * 0.28;

    // 瓦缝：左右各 1.5px 压暗；行间上缘 2.5px 硬阴影（模拟上一层瓦压边）
    const px = 1 / 16;                          // 一片瓦 = 16px（512/32）
    const seam = 0.8 * px, shadow = 1.4 * px;
    if (fx < seam || fx > 1 - seam) b *= 0.42;
    if (fy < shadow) b *= 0.36;

    // 颗粒 + 斑驳：把对比度抬到目标区间（瓦面不是纯色）
    const grain = (hash2(Math.floor(u * SIZE), Math.floor(v * SIZE), 1307) - 0.5) * 26;
    const mott = fbm(u * 4, v * 4, 14, 3, 1311);
    b += grain + (mott - 0.5) * 32;
    // 压完阴影整体会偏暗，抬回目标均值区间（mean 要留在 75–90）
    b = b * 1.18;
    b = Math.max(30, Math.min(128, b));
    // 暖灰瓦色（略偏暖，和 brick 的黄砖区分开）
    return [b * 1.03, b * 0.99, b * 0.93];
  },
  // 车道标线（白漆，带磨损）
  lane_mark(u, v) {
    const wear = fbm(u, v, 12, 3, 151);
    const b = wear > 0.42 ? 232 + wear * 20 : 150 + wear * 30;
    return [b, b * 0.99, b * 0.94];
  },
  // 路缘石（灰色混凝土，带接缝）
  curb(u, v) {
    const seam = fract(u * 6) < 0.04;
    const n = fbm(u, v, 16, 3, 161);
    const b = seam ? 120 : 176 + n * 26;
    return [b, b * 0.995, b * 0.97];
  },
  // 斑马线（白色粗条）
  crosswalk(u, v) {
    const stripe = fract(u * 5) < 0.5;
    const n = fbm(u, v, 10, 3, 171) * 18;
    const b = stripe ? 226 + n : 74 + n;
    return [b, b * 0.99, b * 0.96];
  },
  // 积雪地面（近白 + 淡蓝阴影 + 轻微风纹）—— 雪天天气用
  snow(u, v) {
    const n = fbm(u, v, 18, 4, 181);
    const ripple = 0.5 + 0.5 * Math.sin((u * 5 + v * 2) * Math.PI * 2);
    const b = 222 + n * 28 + ripple * 8;
    return [Math.min(255, b * 0.985), Math.min(255, b), Math.min(255, b * 1.02)];
  },
  // 红砖墙
  brick(u, v) {
    const bh = 1 / 16, bw = 1 / 8;
    const row = Math.floor(v / bh);
    const offset = row % 2 === 0 ? 0 : bw / 2;
    const bu = fract((u + offset) / bw), bv = fract(v / bh);
    const mortar = bu < 0.08 || bv < 0.12;
    const n = fbm(u, v, 22, 3, 141);
    if (mortar) return [176 + n * 18, 170 + n * 18, 160 + n * 18];
    return [134 + n * 34, 74 + n * 24, 58 + n * 20];
  },

  // 【修正 112】夜景写字楼立面：浅灰水泥墙 + 3 列 4 排窗，
  // 约 1/3 的窗户"亮着"（暖黄），其余是深色玻璃。512px 铺 512 units ≈ 13m，
  // 一格窗约 4m 宽、一层约 3.2m，正好是真实写字楼的比例。
  facade_office_night(u, v) {
    const n = fbm(u, v, 18, 3, 211);
    // 瓷砖缝 + 竖向雨痕（远看是脏旧的浅灰墙，不是纯色板）
    let wall = 104 + n * 26;
    const tu = fract(u * 8), tv = fract(v * 8);
    if (tu < 0.05 || tv < 0.05) wall -= 16;
    const streak = clamp01((fbm(u * 4, v * 0.22, 10, 2, 213) - 0.44) * 2.2);
    wall -= streak * 34;

    const cols = 4, rows = 6;
    const cu = fract(u * cols), cv = fract(v * rows);
    const cx = Math.floor(u * cols), cy = Math.floor(v * rows);
    // 窗洞
    if (cu > 0.17 && cu < 0.83 && cv > 0.20 && cv < 0.68) {
      const h = hash2(cx, cy, 217);
      if (h < 0.13) {   // 亮灯窗：暖白，逐格亮度略不同（夜景里亮灯是少数）
        const w = 0.82 + 0.18 * hash2(cx, cy, 219);
        return [250 * w + 6, 233 * w + 6, 196 * w + 6];
      }
      const g = 14 + fbm(u * 18, v * 18, 12, 2, 221) * 18;   // 暗玻璃带一点反光
      return [g * 0.92, g, g * 1.14];
    }
    // 窗框/窗台
    if (cu > 0.08 && cu < 0.92 && ((cv >= 0.68 && cv < 0.78) || (cv >= 0.14 && cv < 0.21) || cu < 0.23 || cu > 0.77)) {
      return [70 + n * 14, 70 + n * 14, 68 + n * 14];
    }
    return [wall, wall * 0.99, wall * 0.945];
  },

  // 【修正 112】夜景红砖住宅：红砖 + 2 列 4 排小窗，亮灯率略低（住宅睡得早）
  facade_brick_night(u, v) {
    const bh = 1 / 20, bw = 1 / 9;
    const row = Math.floor(v / bh);
    const off = row % 2 === 0 ? 0 : bw / 2;
    const bu = fract((u + off) / bw), bv = fract(v / bh);
    const n = fbm(u, v, 24, 3, 231);
    let wall = 0;
    if (bu < 0.09 || bv < 0.10) wall = 172 + n * 16;           // 灰浆缝
    else wall = 0;                                              // 砖面下面单独算
    const brickR = 96 + n * 30, brickG = 52 + n * 20, brickB = 42 + n * 18;

    const cols = 3, rows = 5;
    const cu = fract(u * cols), cv = fract(v * rows);
    const cx = Math.floor(u * cols), cy = Math.floor(v * rows);
    const base = wall ? [wall, wall * 0.985, wall * 0.95] : [brickR, brickG, brickB];
    if (cu > 0.20 && cu < 0.80 && cv > 0.22 && cv < 0.66) {
      if (hash2(cx, cy, 233) < 0.10) return [248, 230, 192];
      const g = 13 + fbm(u * 16, v * 16, 10, 2, 235) * 16;
      return [g * 0.9, g, g * 1.1];
    }
    if (cu > 0.14 && cu < 0.86 && ((cv >= 0.66 && cv < 0.74) || (cv >= 0.16 && cv < 0.23) || cu < 0.25 || cu > 0.75)) {
      return [168 + n * 14, 162 + n * 14, 150 + n * 14];
    }
    return base;
  },

  // 【修正 112】夜景玻璃幕墙：密排 4 列 5 排玻璃 + 金属竖梃，约 1/4 亮灯
  facade_glass_night(u, v) {
    const cols = 5, rows = 8;
    const cu = fract(u * cols), cv = fract(v * rows);
    const cx = Math.floor(u * cols), cy = Math.floor(v * rows);
    const n = fbm(u, v, 20, 3, 241);
    if (cu < 0.09 || cv < 0.08) return [82 + n * 16, 82 + n * 16, 84 + n * 16];   // 竖梃/横梁
    if (hash2(cx, cy, 243) < 0.12) return [250, 232, 194];
    // 暗玻璃：上亮下暗的反射渐变 + 蓝调
    const grad = 0.55 + 0.45 * (1 - cv);
    return [10 + grad * 16 + n * 6, 14 + grad * 20 + n * 6, 20 + grad * 24 + n * 6];
  },

  // 【修正 114】农场红谷仓板墙：竖向木条 + 深色板缝 + 雨水褪色。
  // 512px 铺 512 units 时，一条板约 0.8m 宽，正是老谷仓的比例。
  barn_red(u, v) {
    const bw = 1 / 12;                       // 12 条竖板（uv 放大后单条约 0.5m）
    const bu = fract(u / bw);
    const bi = Math.floor(u / bw) % 12;
    const n = fbm(u, v, 26, 3, 301);
    // 板缝：稍微加宽到 9%，并给每条板独立的明暗，远看不会糊成一块橙色
    if (bu > 0.91) return [32 + n * 8, 15 + n * 5, 12 + n * 4];
    const plank = hash2(bi, 0, 307) * 26 - 13;
    // 板面：深红漆，竖向刷痕
    const streak = fbm(u * 3, v * 0.6, 14, 3, 303);
    let r = 126 + plank + n * 26 - streak * 26;
    let g = 46 + plank * 0.45 + n * 18 - streak * 13;
    let b = 40 + plank * 0.35 + n * 16 - streak * 10;
    // 顶部/底部积灰：整体压暗一点，避免像新刷的塑料板
    const wear = clamp01((fbm(u * 2, v * 5, 12, 2, 305) - 0.5) * 1.8);
    r -= wear * 18; g -= wear * 8; b -= wear * 6;
    return [r, g, b];
  },

  // 【修正 118q】谷仓屋顶：深灰褐沥青瓦，横向瓦排 + 错缝 + 少量锈迹。
  // blacktop_ext_02 在农场强曝光下仍偏米褐，自绘深色瓦面才能压住红墙。
  barn_roof(u, v) {
    const row = 1 / 14;                       // 14 排瓦
    const rv = fract(v / row);
    const rowIdx = Math.floor(v / row);
    const off = (rowIdx % 2) * 0.5;           // 奇偶排错半块，避免整齐网格
    const col = 1 / 9;
    const cu = fract(u / col + off);
    const n = fbm(u, v, 24, 3, 501);
    // 瓦缝：横向压深 + 每块右缘一道细缝
    if (rv > 0.93 || cu > 0.95) return [10 + n * 4, 10 + n * 4, 9 + n * 3];
    // 瓦面：深灰褐，带颗粒与雨水褪色（强曝光下仍要读成深色屋面）
    let b = 30 + n * 13;
    const grain = hash2(Math.floor(u * 512), Math.floor(v * 512), 503) * 7;
    b += grain;
    const rust = clamp01((fbm(u * 2.5, v * 3.5, 10, 2, 505) - 0.62) * 3.2);
    return [b + rust * 12, b + rust * 6, b - rust * 1];
  },

  // 【修正 118q】谷仓大门：深褐竖向木板，板缝压黑 + 雨水脏边。
  // 原 wood/barn01 在强曝光下整扇门发白，和红墙白框抢视线。
  barn_door(u, v) {
    const bw = 1 / 8;                         // 8 条竖板
    const bu = fract(u / bw);
    const n = fbm(u, v, 26, 3, 511);
    if (bu > 0.93) return [18 + n * 5, 14 + n * 4, 11 + n * 3];
    // 强曝光会把门板整体抬亮约 2 倍，基色必须压到深褐
    let r = 56 + n * 16, g = 42 + n * 12, b = 30 + n * 9;
    // 竖向木纹
    const streak = fbm(u * 4, v * 0.7, 18, 3, 513);
    r -= streak * 12; g -= streak * 9; b -= streak * 6;
    // 底部泥污 / 顶部积灰
    const grime = clamp01((fbm(u * 2, v * 6, 12, 2, 515) - 0.5) * 1.8);
    r -= grime * 14; g -= grime * 10; b -= grime * 7;
    return [r, g, b];
  },

  // 【修正 118q】土路车辙：深色压实土，细颗粒 + 纵向磨痕。
  // 作为两条窄条贴在 farm_road 上，打破"一整条均匀硬化路"的观感。
  farm_rut(u, v) {
    const n = fbm(u, v, 30, 4, 521);
    const grain = hash2(Math.floor(u * 512), Math.floor(v * 512), 523) * 10;
    let r = 58 + n * 18 + grain, g = 52 + n * 16 + grain, b = 45 + n * 13 + grain;
    const streak = fbm(u * 8, v * 0.8, 16, 2, 525);
    r -= streak * 10; g -= streak * 8; b -= streak * 6;
    return [r, g, b];
  },

  // 【修正 118p】农场土路：自带 roaddirt/dirt_ext 都有横向轮胎纹，铺到 12m 路上会读成"木排"。
  // 自绘一张无方向性车辙的暖褐土：低频土色 + 细碎石 + 轻微纵向压痕，任意缩放都不出横条。
  farm_road(u, v) {
    const n = fbm(u, v, 22, 4, 401);
    let r = 86 + n * 22, g = 80 + n * 20, b = 72 + n * 18;
    // 细碎石：低频哈希稀疏点亮
    const h = hash2(Math.floor(u * 512), Math.floor(v * 512), 403);
    if (h > 0.986) { r += 30; g += 26; b += 20; }
    else if (h < 0.012) { r -= 24; g -= 20; b -= 14; }
    // 纵向压痕（沿路方向），刻意不做横向条带
    const rut = fbm(u * 5.5, v * 1.1, 14, 2, 405);
    r -= rut * 12; g -= rut * 10; b -= rut * 7;
    // 大块深浅斑，打破平铺感
    const patch = clamp01((fbm(u * 1.8, v * 2.2, 10, 3, 407) - 0.5) * 1.6);
    r -= patch * 22; g -= patch * 18; b -= patch * 13;
    return [r, g, b];
  },

  // 【修正 114】谷仓白色饰边/门框：白漆木板 + 灰缝 + 脏边
  barn_white(u, v) {
    const bw = 1 / 10;
    const bu = fract(u / bw);
    const n = fbm(u, v, 22, 3, 311);
    if (bu > 0.93) return [150 + n * 12, 148 + n * 12, 142 + n * 12];
    const grime = clamp01((fbm(u * 5, v * 1.6, 16, 2, 313) - 0.55) * 2.4);
    const base = 214 + n * 22 - grime * 46;
    return [base * 1.0, base * 0.98, base * 0.94];
  },
};

// ---------------------------------------------------------------- 生成
function ensureDir(d) { mkdirSync(d, { recursive: true }); }

/** 材质属性（surfaceprop 影响脚步声/弹痕） */
const SURFPROP = {
  facade_tile: "tile", facade_concrete: "concrete", facade_plaster: "plaster",
  shopfront: "metal", window_glass: "glass", sidewalk_tile: "concrete",
  asphalt: "asphalt", grass: "grass", roof: "concrete", brick: "brick",
  lane_mark: "concrete", curb: "concrete", crosswalk: "concrete", snow: "snow",
  facade_office_night: "concrete", facade_brick_night: "brick", facade_glass_night: "glass",
  barn_red: "wood", barn_white: "wood", farm_road: "dirt",
  barn_roof: "concrete", barn_door: "wood", farm_rut: "dirt",
  // 【R475】四类补齐材质的脚步声/弹痕面属性（都用 L4D2 已有的 surfaceprop 名，避免未知告警）
  fabric_cloth: "carpet", deck_wet: "metal", hazard_stripe: "metal", rust_metal: "metal",
};

// 【R475】需要额外着色键的材质：湿甲板要 phong 高光 + env_cubemap 反射，
// 否则「湿」只能靠贴图明暗假装，站着不动看不出水膜。
// 注意 $envmap env_cubemap 取的是运行时 buildcubemaps 烤进 BSP 的反射球，
// 没有烤过时会退回天空盒——观感是「亮一点」而不是全黑，属于安全失败。
const VMT_EXTRA = {
  deck_wet: `
    "$phong" "1"
    "$phongexponent" "9"
    "$phongboost" "1.6"
    "$phongfresnelranges" "[0 0.42 1]"
    "$envmap" "env_cubemap"
    "$envmapcontrast" "0.8"
    "$envmaptint" "[0.72 0.76 0.82]"`,
};

// 【修正 120】农场土路不再用自绘的平纹贴图：
// 平纹贴图对比度太低，压不住 lightmap 的菱形格子（实拍会读成一格一格的"水泥砖"）。
//
// 【修正 126】换成 roaddirt03 后，静态高处看确实是棕色土路，但玩家眼高（z=581）低角度
// 看 p1 时，整条路被阳光洗成一块浅灰"水泥台"，还带 620u 路块接缝，完全不像农场。
// 2026-11-21 材质 A/B 确认：那块白铺装就是 farm_road 本身，不是混凝土掩体。
// 最终改用干草底图 `nature/hay001` + `$color2` 压成深褐：既保留麦茬高频细节，
// 又能在低角度读出"铺着干草的农场土路"，不再泛白。车辙仍用 roaddirt03，
// 两条棕色压实带叠在褐路上，路线一眼可辨。
// 【修正 129】p1 全黑排查证明不是材质问题；同时发现生成器每次出图都会把游戏里的
// farm_road.vmt 用这里生成的旧版本覆盖回去，手动改游戏 VMT 活不过下一次生成。
// 实拍最稳的是 wheat61 的 roaddirt03 棕色土路，就把它写死在这里，让生成/同步同源。
const BASETEX_OVERRIDE = {
  farm_road: { tex: "nature/roaddirt03" },
  farm_rut:  { tex: "nature/roaddirt03" },
};

function vmt(name) {
  const sp = SURFPROP[name] || "concrete";
  const ov = BASETEX_OVERRIDE[name];
  // 有覆盖项时用官方贴图 + 染色，否则用本工程自绘的 coord2map/<name>
  const tex = ov ? ov.tex : `${PREFIX}/${name}`;
  const c2 = ov && ov.color2 ? `\n    "$color2" "${ov.color2}"` : "";
  // 【R475】湿甲板等需要额外着色键的材质，把 EXTRA 块拼进去（默认空）
  const extra = VMT_EXTRA[name] || "";
  return `"LightmappedGeneric"
{
    "$basetexture" "${tex}"
    "$surfaceprop" "${sp}"${c2}${extra}
    "$bumpmap" ""
}
`;
}

function vtexPath() {
  const p = join(GAME, "bin", "vtex.exe");
  return existsSync(p) ? p : null;
}

function mustRegen(name) {
  const vtf = join(OUTDIR, `${name}.vtf`);
  const vm = join(OUTDIR, `${name}.vmt`);
  if (!existsSync(vtf) || !existsSync(vm)) return true;
  try {
    const st = statSync(vtf);
    if (st.size < 1000) return true;
    // 尺寸/版本不符则重生成（文件头里记着宽高）
    const fd = readFileSync(vtf).subarray(0, 60);
    if (fd.readUInt16LE(16) !== SIZE) return true;
    return false;
  } catch { return true; }
}

/** 生成一张：直接算像素 → 写 VTF（不落 TGA，内存只留一张图） */
function generateOne(name) {
  const fn = TEX[name];
  const buf = buildVtf(SIZE, SIZE, fn, { srgb: true, mipmaps: true });
  const v = validateVtf(buf);
  if (!v.ok) throw new Error(`VTF 自检失败：${v.why}`);
  writeFileSync(join(OUTDIR, `${name}.vtf`), buf);
  writeFileSync(join(OUTDIR, `${name}.vmt`), vmt(name), "utf8");
  return buf.length;
}

function main() {
  if (flag("--list")) {
    if (!existsSync(OUTDIR)) { console.log("还没有生成任何贴图。"); return; }
    const files = readdirSync(OUTDIR).filter((f) => f.endsWith(".vtf"));
    let total = 0;
    for (const f of files) { const s = statSync(join(OUTDIR, f)).size; total += s; console.log(`  ${f.padEnd(26)} ${(s / 1024).toFixed(0)} KB`); }
    console.log(`共 ${files.length} 张，合计 ${(total / 1024 / 1024).toFixed(2)} MB`);
    return;
  }

  ensureDir(OUTDIR);
  // 【修正 112】--only a,b,c：只生成指定贴图，避免为新增材质把整套 256 贴图重算一遍
  const only = opt("--only", "");
  const allNames = Object.keys(TEX);
  const names = only ? only.split(",").map((s) => s.trim()).filter((n) => TEX[n]) : allNames;
  console.log(`[gen-textures] 目标尺寸 ${SIZE}×${SIZE}，共 ${names.length} 张；输出：${OUTDIR}`);
  let made = 0, skipped = 0, failed = 0;
  let idx = 0;
  for (const name of names) {
    idx++;
    console.log(`##PROG|${Math.round((idx / names.length) * 100)}|生成贴图 ${idx}/${names.length}：${name}`);
    if (!mustRegen(name)) { skipped++; continue; }
    try {
      const bytes = generateOne(name);
      made++;
      console.log(`  ✅ ${name}.vtf  ${(bytes / 1024).toFixed(0)} KB`);
    } catch (e) {
      failed++;
      console.error(`  ❌ ${name}：${e.message}`.slice(0, 300));
    }
  }
  let total = 0;
  for (const f of readdirSync(OUTDIR)) if (f.endsWith(".vtf")) total += statSync(join(OUTDIR, f)).size;
  console.log(`[gen-textures] 生成 ${made}，跳过 ${skipped}，失败 ${failed}；VTF 合计 ${(total / 1024 / 1024).toFixed(2)} MB`);
  console.log(`[gen-textures] 材质名形如：${PREFIX}/<名字>（在 --material-* 里直接用）`);
}

main();






